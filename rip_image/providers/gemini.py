"""Google Gemini native vision provider."""

from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from ..errors import ProviderError
from ..util import LOG
from .base import VisionProvider, parse_json_response
from .openai_compat import _cache_path, _read_cache, _sanitize, _write_cache, encode_image, image_cache_key


class GeminiProvider(VisionProvider):
    name = "gemini"

    def _post(self, model: str, prompt: str, image_b64: str, max_tokens: int) -> str:
        url = f"{self.config.base_url.rstrip('/')}/models/{model}:generateContent?key={self.config.api_key}"
        body = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {"inline_data": {"mime_type": "image/jpeg", "data": image_b64}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_tokens, "responseMimeType": "application/json"},
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "rip-image/0.1"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.config.timeout, context=ssl.create_default_context()) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8", errors="replace")
            raise ProviderError(f"Gemini returned HTTP {exc.code}: {_sanitize(body_text, self.config.api_key)}") from exc
        except urllib.error.URLError as exc:
            raise ProviderError(f"Gemini unreachable: {_sanitize(str(exc.reason), self.config.api_key)}") from exc
        except TimeoutError as exc:
            raise ProviderError(f"Gemini timed out after {self.config.timeout:g}s") from exc
        try:
            payload = json.loads(raw)
        except ValueError as exc:
            raise ProviderError(f"Gemini returned non-JSON: {_sanitize(raw, self.config.api_key)}") from exc
        if not isinstance(payload, dict):
            raise ProviderError("Gemini returned an unexpected payload")
        candidates = payload.get("candidates") or []
        if not candidates:
            feedback = payload.get("promptFeedback") or {}
            raise ProviderError(f"Gemini returned no candidates: {_sanitize(str(feedback), self.config.api_key)}")
        candidate = candidates[0]
        parts = ((candidate.get("content") or {}).get("parts") or [])
        text = "\n".join(part.get("text", "") for part in parts if isinstance(part, dict) and isinstance(part.get("text"), str))
        finish = str(candidate.get("finishReason") or "")
        if finish == "MAX_TOKENS":
            raise ProviderError("Gemini answer was cut off at maxOutputTokens")
        if not text:
            raise ProviderError(f"Gemini returned no text (finish reason: {finish or 'unknown'})")
        return text

    def analyze(self, image_path: Path, prompt: str, *, cache_key: str | None = None) -> tuple[dict[str, Any], bool]:
        image_b64, _ = encode_image(image_path, self.config.max_side)
        errors: list[str] = []
        for model in self.config.models:
            key = cache_key or image_cache_key(image_path, prompt, model)
            cached = _read_cache(_cache_path(self.config.cache_dir, key))
            if cached is not None:
                return cached, True
            try:
                text = self._post(model, prompt, image_b64, self.config.max_tokens)
                data = parse_json_response(text)
                data.setdefault("_provider", self.name)
                data.setdefault("_model", model)
                _write_cache(_cache_path(self.config.cache_dir, key), data)
                return data, False
            except (ProviderError, ValueError) as exc:
                errors.append(f"{model}: {exc}")
                LOG.warning("Gemini model %s failed: %s", model, exc)
        raise ProviderError("all configured Gemini models failed: " + " | ".join(errors[-3:]))
