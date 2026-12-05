"""Model Context Protocol server for REA Image.

Every tool returns a JSON-serialisable envelope with ``ok`` so an agent can read
failures instead of receiving an opaque protocol error. Analysis tools never
invent semantic content; pass ``semantic`` explicitly or use the review flow.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import __version__
from .analysis.pipeline import AnalysisRun, analyse_image as run_image_analysis
from .errors import InputError, ReaImageError
from .export.writers import analysis_dict, export_bundle, export_prompts
from .models import EvidenceCategory
from .providers.base import normalize_semantic
from .util import LOG, load_env_file, setup_logging

mcp = FastMCP(
    "rea-image",
    instructions=(
        "Image analysis and prompt-to-image MCP server. Tools measure an image (colors, lighting, camera, framing, quality, EXIF), "
        "separate observed from inferred and uncertain claims, and write a standalone text-to-image prompt to remake or recreate the scene "
        "(default mode='text', without requiring a reference image). Semantic description is never invented: supply it explicitly or use the CLI review workflow. "
        "Before providing a generated prompt to the user, ask: 'Would you like to add extra features in the image?' "
        "If yes, pass their additions in extra_features to generate_image_prompt, analyse_image, export_prompt_txt, or export_analysis."
    ),
)

SEMANTIC_SCHEMA_HINT = (
    "Optional semantic description object with fields such as main_subject, subject_appearance, subject_pose, "
    "scene_description, materials_textures, photography_style, light_direction, light_quality, camera_angle, "
    "depth_of_field, color_notes, mood, subject_box. Only include what is visible."
)


def _semantic(semantic: dict[str, Any] | None):
    if semantic is None:
        return None
    try:
        return normalize_semantic(semantic, source="mcp_client", confidence=0.78)
    except (TypeError, ValueError) as exc:
        raise InputError(f"semantic object is not usable: {exc}") from exc


def _run(
    image_path: str,
    *,
    max_side: int,
    semantic: dict[str, Any] | None,
    use_provider: bool | None = None,
    knowledge: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
) -> AnalysisRun:
    return run_image_analysis(
        image_path,
        max_side=max_side,
        semantic=_semantic(semantic),
        use_provider=use_provider,
        knowledge=knowledge,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )


def _envelope(run: AnalysisRun, **extra: Any) -> dict[str, Any]:
    a = run.analysis
    payload: dict[str, Any] = {
        "ok": True,
        "image": a.source.filename,
        "summary": {
            "style": a.style.primary,
            "style_confidence": a.style.confidence,
            "subject": a.semantic.main_subject if a.semantic else None,
            "frame": f"{a.metadata.width}x{a.metadata.height}",
            "aspect_ratio": a.metadata.aspect_ratio,
            "orientation": a.metadata.orientation,
            "prompt_score": a.prompt.quality.score,
            "prompt_passed": a.prompt.quality.passed,
            "evidence": len(a.evidence),
            "contradictions": len(a.contradictions),
            "provider_status": a.provider.status,
        },
        "analysis": analysis_dict(a),
    }
    payload.update(extra)
    return payload


def _module_payload(run: AnalysisRun, module: str) -> dict[str, Any]:
    a = run.analysis
    data = getattr(a, module).model_dump(mode="json")
    evidence = [item.model_dump(mode="json") for item in a.evidence if item.module == module]
    return {
        "ok": True,
        "image": a.source.filename,
        "module": module,
        "result": data,
        "evidence": evidence,
        "counts": {
            category.value: sum(1 for item in evidence if item["category"] == category.value)
            for category in EvidenceCategory
        },
        "contradictions": [c.model_dump(mode="json") for c in a.contradictions],
        "uncertainties": a.uncertainties,
    }


def _failure(exc: Exception) -> dict[str, Any]:
    if isinstance(exc, ReaImageError):
        return exc.as_dict()
    return {"ok": False, "code": "internal_error", "error": str(exc)}


def _guard(fn):
    """Decorator that converts expected failures into structured MCP results."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - tool boundary returns JSON errors
            LOG.warning("MCP tool failed: %s", exc)
            return _failure(exc)

    return wrapper


@mcp.tool()
@_guard
def analyse_image(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
    use_provider: bool | None = None,
    knowledge: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
    output_dir: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Analyse one image and return the full evidence-based dossier and remake prompt.

    Args:
        image_path: Local path to a JPEG, PNG, WebP, TIFF, BMP, GIF, PPM or JPEG 2000 image.
        max_side: Long side of the bounded RGB analysis copy in pixels (128-8192).
        semantic: Optional sighted description. See SEMANTIC_SCHEMA_HINT. Never fabricated by this server.
        use_provider: Ask a configured vision provider for the semantic pass. Leave unset to follow REA_IMAGE_VLM (off unless opted in).
        knowledge: Retrieve relevant built-in photography knowledge.
        extra_features: Optional user-requested extra features to include in the prompt.
        prompt_mode: 'text' (default) writes a standalone prompt to remake/recreate the image; 'reference' keeps reference-image instructions.
        output_dir: When set, write the complete artefact tree to this directory.
        overwrite: Replace existing files in output_dir.
    """

    run = _run(
        image_path,
        max_side=max_side,
        semantic=semantic,
        use_provider=use_provider,
        knowledge=knowledge,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )
    extra: dict[str, Any] = {}
    if output_dir:
        result = export_bundle(run, output_dir, overwrite=overwrite)
        extra["outputs"] = result.as_dict()
    return _envelope(run, **extra)


@mcp.tool()
@_guard
def analyse_composition(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Measure framing, subject placement, thirds alignment, symmetry, balance and negative space."""

    run = _run(image_path, max_side=max_side, semantic=semantic, use_provider=False, knowledge=False)
    return _module_payload(run, "composition")


@mcp.tool()
@_guard
def analyse_lighting(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Measure key-light direction, contrast ratio, shadow softness, fill, rim and clipping."""

    run = _run(image_path, max_side=max_side, semantic=semantic, use_provider=False, knowledge=False)
    return _module_payload(run, "lighting")


@mcp.tool()
@_guard
def analyse_camera(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate camera angle, perspective, apparent lens class, depth of field and EXIF settings."""

    run = _run(image_path, max_side=max_side, semantic=semantic, use_provider=False, knowledge=False)
    return _module_payload(run, "camera")


@mcp.tool()
@_guard
def analyse_colors(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Extract the palette, saturation, contrast, white balance, tint and grading style."""

    run = _run(image_path, max_side=max_side, semantic=semantic, use_provider=False, knowledge=False)
    return _module_payload(run, "colors")


@mcp.tool()
@_guard
def analyse_quality(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Measure sharpness, noise, grain, compression artefacts, motion blur and resolution class."""

    run = _run(image_path, max_side=max_side, semantic=semantic, use_provider=False, knowledge=False)
    return _module_payload(run, "quality")


@mcp.tool()
@_guard
def generate_image_prompt(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
    knowledge: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
) -> dict[str, Any]:
    """Generate a standalone text-to-image prompt to remake/recreate the image, plus quality report.

    Before presenting the prompt to the user, ask if they would like to add extra features in the image;
    if yes, call again with extra_features.
    """

    run = _run(
        image_path,
        max_side=max_side,
        semantic=semantic,
        knowledge=knowledge,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )
    prompt = run.analysis.prompt
    return {
        "ok": True,
        "image": run.analysis.source.filename,
        "mode": prompt.mode,
        "universal": prompt.universal,
        "negative": prompt.negative,
        "extra_features": prompt.extra_features,
        "sections": prompt.sections,
        "adaptations": prompt.adaptations,
        "quality": prompt.quality.model_dump(mode="json"),
        "semantic_available": run.analysis.semantic is not None,
        "provider_status": run.analysis.provider.status,
        "addon_question": "Would you like to add extra features in the image?",
    }


@mcp.tool()
@_guard
def generate_negative_prompt(
    image_path: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
    knowledge: bool = True,
) -> dict[str, Any]:
    """Generate the negative prompt tailored to measured depth of field, tone and composition."""

    run = _run(image_path, max_side=max_side, semantic=semantic, knowledge=knowledge)
    return {
        "ok": True,
        "image": run.analysis.source.filename,
        "negative": run.analysis.prompt.negative,
        "quality": run.analysis.prompt.quality.model_dump(mode="json"),
    }


@mcp.tool()
@_guard
def export_prompt_txt(
    image_path: str,
    output_dir: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
    knowledge: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Write image_prompt.txt and negative_prompt.txt to output_dir."""

    run = _run(
        image_path,
        max_side=max_side,
        semantic=semantic,
        knowledge=knowledge,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )
    result = export_prompts(run, output_dir, overwrite=overwrite)
    return {
        "ok": True,
        "image": run.analysis.source.filename,
        "output_dir": str(result.output_dir),
        "prompt_txt": str(result.prompt_txt),
        "negative_txt": str(result.negative_txt),
        "extra_features": run.analysis.prompt.extra_features,
        "quality": run.analysis.prompt.quality.model_dump(mode="json"),
    }


@mcp.tool()
@_guard
def export_analysis(
    image_path: str,
    output_dir: str,
    max_side: int = 1600,
    semantic: dict[str, Any] | None = None,
    knowledge: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
    overwrite: bool = False,
) -> dict[str, Any]:
    """Write the complete artefact tree: prompts, IMAGE.md, analysis.json, report.html, evidence/ and assets/."""

    run = _run(
        image_path,
        max_side=max_side,
        semantic=semantic,
        knowledge=knowledge,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )
    result = export_bundle(run, output_dir, overwrite=overwrite)
    return {
        "ok": True,
        "image": run.analysis.source.filename,
        "outputs": result.as_dict(),
        "extra_features": run.analysis.prompt.extra_features,
        "quality": run.analysis.prompt.quality.model_dump(mode="json"),
    }


def main() -> int:
    load_env_file(Path.cwd() / ".env")
    setup_logging()
    LOG.info("starting rea-image MCP server %s (stdio)", __version__)
    mcp.run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
