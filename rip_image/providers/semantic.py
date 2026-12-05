"""Semantic vision pass: request contract, provider factory and result mapping."""

from __future__ import annotations

import time
from pathlib import Path

from ..config import ProviderConfig
from ..errors import ProviderError
from ..models import ProviderResult, SemanticResult
from ..util import LOG
from .base import VisionProvider, normalize_semantic
from .gemini import GeminiProvider
from .openai_compat import OpenAICompatibleProvider

SEMANTIC_PROMPT = """You are a senior photography analyst reverse-engineering a reference image so another image-generation model can reconstruct it.

Return exactly one JSON object. Do not use markdown fences. Do not add commentary outside the object.

Rules:
- Describe only what is visible in the image. Never invent a hidden location, camera model, exact lens, photographer, or identity.
- Do not name real people. If a person appears, describe visible appearance and clothing instead of identity.
- Separate direct observation from inference. Put anything you cannot see clearly into "uncertainties".
- Be specific and compact. Prefer concrete nouns, materials, colours and spatial relationships over adjectives.
- Describe the subject's position in the frame and its relative scale.
- Describe the lighting direction and quality you can see, and the background as it actually appears.
- If the image contains text or logos, transcribe or describe them in "text_or_logos"; otherwise use null.
- "subject_box" must be normalized [x, y, width, height] in 0..1, tightly around the main subject, or null.

JSON shape:
{
  "main_subject": "one sentence naming and describing the primary subject",
  "subject_appearance": "age range only if clearly visible, build, hair, skin/fur/material, facial expression, distinguishing visible features; no identity",
  "subject_pose": "body orientation, gaze, gesture, action, camera-awareness",
  "clothing_accessories": "garments, fabrics, colours, jewellery, props worn; null if none",
  "secondary_subjects": ["other people or objects that matter compositionally"],
  "objects_relationships": "how objects are arranged relative to each other and to the subject",
  "scene_description": "the environment as seen, indoor/outdoor only if visible, surfaces, architecture, weather",
  "background_objects": ["distinct background objects"],
  "materials_textures": "visible materials and surface finishes: skin, fabric weave, metal, glass, wood, stone, food texture, etc.",
  "photography_style": "commercial/product, editorial, portrait, fashion, cinematic still, architectural, landscape, lifestyle, documentary, minimalist, food, still life, or another precise style",
  "light_sources": ["visible or strongly implied light sources"],
  "light_direction": "direction and height of the key light as seen",
  "light_quality": "hard/soft, contrast, fill, rim, colour temperature",
  "camera_angle": "apparent camera height and angle",
  "lens_appearance": "apparent perspective and depth-of-field character; do not state an exact focal length",
  "depth_of_field": "what is sharp and what is blurred",
  "color_notes": "palette, dominant hues, grade, saturation, contrast",
  "text_or_logos": "visible text/logos or null",
  "mood": "short mood/tone phrase",
  "subject_box": [0.0, 0.0, 1.0, 1.0],
  "uncertainties": ["properties the image cannot establish"],
  "notes": "anything important not covered above"
}
"""


def provider_from_config(config: ProviderConfig) -> VisionProvider:
    if config.provider == "openai":
        return OpenAICompatibleProvider(config)
    if config.provider == "gemini":
        return GeminiProvider(config)
    raise ProviderError(f"unknown provider: {config.provider}")


def run_semantic_provider(
    image_path: Path,
    config: ProviderConfig | None,
    *,
    requested: bool,
) -> tuple[SemanticResult | None, ProviderResult]:
    if not requested:
        return None, ProviderResult(requested=False, status="skipped")
    if config is None:
        return None, ProviderResult(
            requested=True,
            status="not_configured",
            error="No vision provider configured. Set RIP_IMAGE_VLM_* or GEMINI_API_KEY, or use the agent review workflow.",
        )
    started = time.time()
    try:
        provider = provider_from_config(config)
        data, cached = provider.analyze(image_path, SEMANTIC_PROMPT)
        semantic = normalize_semantic(data, source="vlm", confidence=0.8)
        semantic.notes = (semantic.notes or "")
        if data.get("_model"):
            semantic.model = str(data.get("_model"))
        return semantic, ProviderResult(
            requested=True,
            status="ok",
            provider=config.provider,
            model=str(data.get("_model") or config.model),
            cached=cached,
            duration_seconds=round(time.time() - started, 2),
        )
    except (ProviderError, ValueError, OSError) as exc:
        LOG.warning("vision provider failed: %s", exc)
        return None, ProviderResult(
            requested=True,
            status="failed",
            provider=config.provider,
            model=config.model,
            error=str(exc)[:900],
            duration_seconds=round(time.time() - started, 2),
        )
