"""OpenAI-compatible vision provider (OpenAI, OpenRouter, DashScope, Ollama, vLLM...)."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

from ..errors import ProviderError
from ..util import LOG
from .base import VisionProvider, parse_json_response


def encode_image(path: Path, max_side: int, *, quality: int = 88) -> tuple[str, str]:
    """Return (base64 payload, mime type) for a bounded, orientation-correct JPEG."""
    try:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            buffer = io.BytesIO()
            img.save(buffer, format="JPEG", quality=quality, optimize=True)
        return base64.b64encode(buffer.getvalue()).decode("ascii"), "image/jpeg"
    except (OSError, ValueError) as exc:
        raise ProviderError(f"could not prepare the image for the vision provider: {exc}") from exc


def image_cache_key(path: Path, prompt: str, model: str) -> str:
    h = hashlib.sha256()
    h.update(model.encode("utf-8"))
    h.update(b"\0")
    h.update(prompt.encode("utf-8"))
    h.update(b"\0")
    h.update(path.read_bytes())
    return h.hexdigest()


def _cache_path(cache_dir: Path | None, key: str) -> Path | None:
    if cache_dir is None:
        return None
    return Path(cache_dir) / "vlm" / f"{key}.json"


def _read_cache(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def _write_cache(path: Path | None, data: dict[str, Any]) -> None:
    if path is None:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)
    except OSError as exc:
        LOG.debug("could not write VLM cache: %s", exc)


def _extract_content(payload: dict[str, Any]) -> str:
    choices = payload.get("choices") or []
    if not choices:
        raise ProviderError("vision provider returned no choices")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
        return "\n".join(parts)
    raise ProviderError("vision provider returned an empty message")


def _sanitize(message: str, secret: str) -> str:
    if secret:
        message = message.replace(secret, "[redacted]")
    return message[:900]


class OpenAICompatibleProvider(VisionProvider):
    name = "openai-compatible"

    def _post(self, model: str, prompt: str, image_b64: str, mime: str, max_tokens: int) -> tuple[str, str]:
        url = self.config.base_url
        if not url.rstrip("/").endswith("/chat/completions"):
            url = url.rstrip("/") + "/chat/completions"
        body = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{image_b64}", "detail": "high"},
                        },
                    ],
                }
            ],
            "max_tokens": max_tokens,
            "temperature": 0.2,
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.config.api_key}",
                "User-Agent": "rip-image/0.1",
                "Accept": "application/json",
            },
            method="POST",
        )
        context = ssl.create_default_context()
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout, context=context) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8", errors="replace")
            raise ProviderError(
                f"vision endpoint returned HTTP {exc.code}: {_sanitize(body_text, self.config.api_key)}"
            ) from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"vision endpoint unreachable: {_sanitize(str(exc.reason), self.config.api_key)}") from exc
        except TimeoutError as exc:
            raise ProviderError(f"vision endpoint timed out after {self.config.timeout:g}s") from exc
        try:
            payload = json.loads(raw)
        except ValueError as exc:
            raise ProviderError(f"vision endpoint returned non-JSON: {_sanitize(raw, self.config.api_key)}") from exc
        if not isinstance(payload, dict):
            raise ProviderError("vision endpoint returned an unexpected payload")
        try:
            text = _extract_content(payload)
        except ProviderError:
            error = payload.get("error")
            if isinstance(error, dict):
                raise ProviderError(f"vision provider error: {_sanitize(str(error.get('message') or error), self.config.api_key)}")
            raise
        finish = payload["choices"][0].get("finish_reason") if payload.get("choices") else None
        return text, str(finish or "")

    def analyze(self, image_path: Path, prompt: str, *, cache_key: str | None = None) -> tuple[dict[str, Any], bool]:
        image_b64, mime = encode_image(image_path, self.config.max_side)
        errors: list[str] = []
        for model in self.config.models:
            key = cache_key or image_cache_key(image_path, prompt, model)
            cached = _read_cache(_cache_path(self.config.cache_dir, key))
            if cached is not None:
                return cached, True
            try:
                text, finish = self._post(model, prompt, image_b64, mime, self.config.max_tokens)
                if finish == "length":
                    text, finish = self._post(model, prompt, image_b64, mime, min(self.config.max_tokens * 2, 32000))
                if finish == "length":
                    raise ProviderError("vision answer was cut off at max_tokens")
                data = parse_json_response(text)
                data.setdefault("_provider", self.name)
                data.setdefault("_model", model)
                _write_cache(_cache_path(self.config.cache_dir, key), data)
                return data, False
            except (ProviderError, ValueError) as exc:
                errors.append(f"{model}: {exc}")
                LOG.warning("vision model %s failed: %s", model, exc)
        raise ProviderError("all configured vision models failed: " + " | ".join(errors[-3:]))
