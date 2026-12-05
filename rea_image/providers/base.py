"""Vision provider interface and semantic normalization."""

from __future__ import annotations

import json
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from ..models import SemanticResult

MAX_TEXT = 2400


def clean_text(value: Any, *, limit: int = MAX_TEXT) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float, bool)):
        value = str(value)
    if not isinstance(value, str):
        return None
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", value)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return None
    return text[:limit]


def _text_list(value: Any, *, limit: int = 20) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        parts = [part.strip() for part in re.split(r"[,;\n]", value) if part.strip()]
        return [part[:300] for part in parts[:limit]]
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            text = clean_text(item, limit=300)
            if text:
                out.append(text)
        return out[:limit]
    return []


SEMANTIC_ALIASES = {
    "subject": "main_subject",
    "main subject": "main_subject",
    "primary_subject": "main_subject",
    "appearance": "subject_appearance",
    "subject description": "subject_appearance",
    "pose": "subject_pose",
    "clothing": "clothing_accessories",
    "wardrobe": "clothing_accessories",
    "accessories": "clothing_accessories",
    "objects": "objects_relationships",
    "relationships": "objects_relationships",
    "scene": "scene_description",
    "environment": "scene_description",
    "background": "scene_description",
    "materials": "materials_textures",
    "texture": "materials_textures",
    "style": "photography_style",
    "lighting": "light_direction",
    "light": "light_direction",
    "camera": "camera_angle",
    "lens": "lens_appearance",
    "dof": "depth_of_field",
    "color": "color_notes",
    "colours": "color_notes",
    "text": "text_or_logos",
    "logos": "text_or_logos",
    "notes": "notes",
}


def normalize_semantic(data: dict[str, Any], *, source: str = "agent", confidence: float = 0.78) -> SemanticResult:
    """Coerce an agent/VLM answer into the typed contract without inventing content."""
    if not isinstance(data, dict):
        raise ValueError("semantic input must be a JSON object")
    flat: dict[str, Any] = {}
    canonical_keys: set[str] = set()
    for key, value in data.items():
        raw_norm = str(key).strip().lower().replace("-", "_")
        is_canonical = raw_norm in SemanticResult.model_fields
        norm = raw_norm if is_canonical else SEMANTIC_ALIASES.get(raw_norm, raw_norm)
        if norm != "subject_box" and norm not in SemanticResult.model_fields:
            continue
        if norm == "subject_box" and value is None:
            continue
        is_empty = value in (None, "", [])
        if norm in canonical_keys and not is_canonical:
            continue
        if is_empty and norm in flat and flat[norm] not in (None, "", []):
            continue
        flat[norm] = value
        if is_canonical:
            canonical_keys.add(norm)

    box = flat.get("subject_box")
    if box is not None:
        try:
            box = [float(v) for v in box]
            if len(box) != 4 or not all(0.0 <= v <= 1.0 for v in box):
                box = None
            elif box[2] <= 0.005 or box[3] <= 0.005:
                box = None
        except (TypeError, ValueError):
            box = None

    result = SemanticResult(
        main_subject=clean_text(flat.get("main_subject")),
        subject_appearance=clean_text(flat.get("subject_appearance")),
        subject_pose=clean_text(flat.get("subject_pose")),
        clothing_accessories=clean_text(flat.get("clothing_accessories")),
        secondary_subjects=_text_list(flat.get("secondary_subjects")),
        objects_relationships=clean_text(flat.get("objects_relationships")),
        scene_description=clean_text(flat.get("scene_description")),
        background_objects=_text_list(flat.get("background_objects")),
        materials_textures=clean_text(flat.get("materials_textures")),
        photography_style=clean_text(flat.get("photography_style"), limit=240),
        light_sources=_text_list(flat.get("light_sources")),
        light_direction=clean_text(flat.get("light_direction"), limit=600),
        light_quality=clean_text(flat.get("light_quality"), limit=600),
        camera_angle=clean_text(flat.get("camera_angle"), limit=600),
        lens_appearance=clean_text(flat.get("lens_appearance"), limit=600),
        depth_of_field=clean_text(flat.get("depth_of_field"), limit=600),
        color_notes=clean_text(flat.get("color_notes"), limit=900),
        text_or_logos=clean_text(flat.get("text_or_logos"), limit=600),
        mood=clean_text(flat.get("mood"), limit=300),
        subject_box=box,
        uncertainties=_text_list(flat.get("uncertainties")),
        notes=clean_text(flat.get("notes"), limit=1500),
        source=source,
        confidence=max(0.0, min(1.0, float(confidence))),
    )
    if not any(
        [
            result.main_subject, result.subject_appearance, result.subject_pose,
            result.clothing_accessories, result.scene_description, result.materials_textures,
            result.photography_style, result.notes,
        ]
    ):
        raise ValueError("semantic input contains no usable description fields")
    return result


def semantic_from_analysis(data: dict[str, Any]) -> SemanticResult | None:
    raw = data.get("semantic") if isinstance(data, dict) else None
    if not isinstance(raw, dict):
        return None
    try:
        return normalize_semantic(raw, source=str(raw.get("source") or "agent"), confidence=float(raw.get("confidence") or 0.78))
    except (ValueError, TypeError):
        return None


class VisionProvider(ABC):
    name = "base"

    def __init__(self, config: Any):
        self.config = config
        self.model = config.model

    @abstractmethod
    def analyze(self, image_path: Path, prompt: str, *, cache_key: str | None = None) -> tuple[dict[str, Any], bool]:
        """Return (parsed JSON, cache_hit)."""


def parse_json_response(text: str) -> dict[str, Any]:
    """Extract the last complete top-level JSON object from a model reply."""
    text = text or ""
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.I)
    if re.search(r"</think>", text, flags=re.I):
        text = re.sub(r"^[\s\S]*?</think>", "", text, flags=re.I)
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    decoder = json.JSONDecoder()
    found: dict[str, Any] | None = None
    pos = text.find("{")
    while pos != -1:
        try:
            obj, end = decoder.raw_decode(text, pos)
            if isinstance(obj, dict):
                found = obj
            pos = text.find("{", end)
        except ValueError:
            pos = text.find("{", pos + 1)
    if found is None:
        raise ValueError("vision provider returned no JSON object")
    return found
