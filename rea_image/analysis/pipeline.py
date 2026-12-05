"""Analysis orchestration.

The pipeline is deliberately linear and explicit:

    load -> metadata -> semantic (optional) -> pixels -> style -> evidence
         -> knowledge -> prompt -> quality

Every stage returns typed results plus evidence. The pipeline never upgrades an
estimate to a fact: contradictions are recorded instead of silently resolved,
and unavailable semantic information is reported as a limitation.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..config import ProviderConfig, Settings, get_settings
from ..errors import ConfigError
from ..image_io import LoadedImage, load_image
from ..knowledge.retrieval import KnowledgeBase
from ..models import (
    AnalysisResult,
    Bundle,
    Contradiction,
    Evidence,
    EvidenceCategory,
    PromptResult,
    ProviderResult,
    SemanticResult,
    SourceInfo,
)
from ..prompt.engine import generate_prompt
from ..prompt.quality import check_prompt
from ..providers.base import normalize_semantic
from ..providers.semantic import run_semantic_provider
from ..util import LOG
from .background import analyze_background
from .camera import analyze_camera
from .colors import analyze_colors
from .composition import analyze_composition
from .lighting import analyze_lighting
from .metadata import analyze_metadata
from .quality import analyze_quality
from .style import analyze_style
from .subject import analyze_subject

STYLE_KNOWLEDGE_CATEGORIES = {
    "photography",
    "lighting",
    "composition",
    "camera",
    "color_grading",
    "image_quality",
    "prompt_examples",
}


@dataclass
class AnalysisOptions:
    """Knobs that affect a run without changing the image."""

    max_side: int = 1600
    semantic: SemanticResult | None = None
    use_provider: bool | None = None  # None = follow REA_IMAGE_VLM (off unless opted in)
    provider_config: ProviderConfig | None = None
    knowledge: bool = True
    knowledge_limit: int = 5
    extra_features: str | None = None
    prompt_mode: str = "text"


@dataclass
class AnalysisRun:
    """Internal bundle plus the pixel data needed by exporters and review tools."""

    bundle: Bundle
    loaded: LoadedImage
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def analysis(self) -> AnalysisResult:
        return self.bundle.analysis


def _source_info(loaded: LoadedImage) -> SourceInfo:
    return SourceInfo(
        filename=loaded.path.name,
        path=str(loaded.path),
        sha256=loaded.sha256,
        format=loaded.format,
        width=loaded.width,
        height=loaded.height,
        analysis_width=loaded.analysis_width,
        analysis_height=loaded.analysis_height,
        file_size_bytes=loaded.file_size_bytes,
    )


def _semantic_evidence(semantic: SemanticResult | None) -> list[Evidence]:
    if semantic is None:
        return []
    entries: list[tuple[str, Any]] = [
        ("main subject", semantic.main_subject),
        ("subject appearance", semantic.subject_appearance),
        ("subject pose", semantic.subject_pose),
        ("clothing and accessories", semantic.clothing_accessories),
        ("scene description", semantic.scene_description),
        ("materials and textures", semantic.materials_textures),
        ("photography style", semantic.photography_style),
        ("lighting direction", semantic.light_direction),
        ("lighting quality", semantic.light_quality),
        ("camera angle", semantic.camera_angle),
        ("lens appearance", semantic.lens_appearance),
        ("depth of field", semantic.depth_of_field),
        ("colour notes", semantic.color_notes),
        ("visible text or logos", semantic.text_or_logos),
        ("mood", semantic.mood),
    ]
    out: list[Evidence] = []
    for label, value in entries:
        if not value:
            continue
        out.append(
            Evidence(
                claim=f"Semantic reader described {label}",
                value=value,
                category=EvidenceCategory.INFERRED,
                confidence=semantic.confidence,
                source=semantic.source,
                module="semantic",
                detail="Description supplied by a vision model or the reviewing agent; it is not a pixel measurement.",
            )
        )
    if semantic.subject_box:
        out.append(
            Evidence(
                claim="Semantic reader supplied a normalized subject box",
                value=semantic.subject_box,
                category=EvidenceCategory.INFERRED,
                confidence=semantic.confidence,
                source=semantic.source,
                module="semantic",
            )
        )
    return out


def _dedupe_evidence(items: list[Evidence]) -> list[Evidence]:
    seen: set[tuple[str, str, str]] = set()
    out: list[Evidence] = []
    for item in items:
        key = (item.claim.strip().lower(), str(item.value), item.module)
        if key in seen:
            continue
        seen.add(key)
        out.append(item)
    return out


def _direction_words(text: str | None) -> set[str]:
    if not text:
        return set()
    low = text.lower()
    words: set[str] = set()
    for name, needles in {
        "left": ("left", "camera left", "frame left"),
        "right": ("right", "camera right", "frame right"),
        "top": ("above", "top", "overhead", "from above", "high"),
        "front": ("front", "frontal", "on-axis", "on axis", "face-on"),
        "back": ("back", "behind", "rim", "backlight", "rear"),
    }.items():
        if any(needle in low for needle in needles):
            words.add(name)
    return words


def _shallow_dof(text: str | None) -> bool | None:
    if not text:
        return None
    low = text.lower()
    if any(word in low for word in ("shallow", "blurred background", "background blur", "bokeh", "thin depth")):
        return True
    if any(word in low for word in ("deep focus", "deep depth", "everything sharp", "all in focus", "sharp background")):
        return False
    return None


def _contradictions(
    analysis: AnalysisResult,
    extras: dict[str, Any],
) -> list[Contradiction]:
    out: list[Contradiction] = []
    sem = analysis.semantic

    exif_35 = analysis.metadata.exif.focal_length_35mm
    visual_focal = str((extras.get("camera") or {}).get("visual_focal_class") or analysis.camera.focal_length_class)
    if exif_35 and visual_focal not in ("unknown", "not determinable"):
        apparent = visual_focal.lower()
        if exif_35 <= 35 and ("tele" in apparent or "long" in apparent):
            out.append(
                Contradiction(
                    topic="focal length",
                    detail=(
                        f"EXIF reports {exif_35} mm (35 mm equivalent), which is wide or normal, "
                        f"while the perspective reads as {visual_focal}."
                    ),
                    resolution="EXIF is treated as authoritative for the lens statement; the apparent reading is kept as a visual estimate.",
                    severity="medium",
                )
            )
        elif exif_35 >= 85 and ("wide" in apparent):
            out.append(
                Contradiction(
                    topic="focal length",
                    detail=(
                        f"EXIF reports {exif_35} mm (35 mm equivalent), a short telephoto, "
                        f"while the perspective reads as {visual_focal}."
                    ),
                    resolution="EXIF is treated as authoritative for the lens statement; the apparent reading is kept as a visual estimate.",
                    severity="medium",
                )
            )

    if sem and sem.light_direction:
        measured = _direction_words(analysis.lighting.key_light_direction)
        described = _direction_words(sem.light_direction)
        horizontal = {"left", "right"}
        if measured & horizontal and described & horizontal and not (measured & described):
            out.append(
                Contradiction(
                    topic="key-light direction",
                    detail=(
                        f"Pixel shading suggests light from the {sorted(measured & horizontal)[0]}, "
                        f"while the semantic reader described {sem.light_direction!r}."
                    ),
                    resolution="The measured direction drives the prompt geometry; the semantic description is kept as a competing reading.",
                    severity="medium",
                )
            )

    if sem and sem.depth_of_field:
        described_shallow = _shallow_dof(sem.depth_of_field)
        measured_shallow = analysis.camera.dof_strength >= 0.55
        if described_shallow is not None and described_shallow != measured_shallow:
            out.append(
                Contradiction(
                    topic="depth of field",
                    detail=(
                        f"Semantic reader says {sem.depth_of_field!r}, but the measured focus distribution "
                        f"reads as {analysis.camera.depth_of_field}."
                    ),
                    resolution="The measured focus distribution is used for the depth-of-field instruction; the semantic note remains visible.",
                    severity="low",
                )
            )

    if sem and sem.photography_style:
        semantic_style = sem.photography_style.lower()
        primary = analysis.style.primary.lower()
        keywords = [w for w in re.findall(r"[a-z]+", semantic_style) if len(w) > 3]
        if keywords and not any(word in primary for word in keywords):
            out.append(
                Contradiction(
                    topic="photography style",
                    detail=(
                        f"Semantic reader called this {sem.photography_style!r}; the heuristic scorer "
                        f"prefers {analysis.style.primary!r}."
                    ),
                    resolution="The prompt uses the heuristic label with the semantic style as a qualifier; neither is presented as certain.",
                    severity="low",
                )
            )

    if analysis.metadata.exif_present and analysis.metadata.exif.software:
        software = analysis.metadata.exif.software.lower()
        if any(token in software for token in ("photoshop", "lightroom", "snapseed", "gimp", "capture one")):
            out.append(
                Contradiction(
                    topic="processing history",
                    detail=f"EXIF Software field reports {analysis.metadata.exif.software!r}, so the file was edited after capture.",
                    resolution="Colour, sharpness and retouching findings describe the exported file, not the untouched camera output.",
                    severity="low",
                )
            )

    return out


def _base_uncertainties(analysis: AnalysisResult) -> list[str]:
    items = [
        "Exact camera body, lens model and capture settings are unknowable from pixels alone unless EXIF supplies them.",
        "The subject's identity and anything outside the frame cannot be established from the image.",
        "Lighting directions are inferred from shading and can be ambiguous on flat, frontal or heavily retouched images.",
        "Heuristic scores (style, lens class, depth of field) are estimates with stated confidence, not measurements of the original scene.",
    ]
    if not analysis.metadata.exif_present:
        items.append("No EXIF camera settings were present; all camera and lens values are visual estimates.")
    if not analysis.semantic:
        items.append(
            "No semantic description was supplied, so subject identity, materials, text and scene context are limited to measurable evidence."
        )
    if analysis.provider.status == "not_configured":
        items.append("A vision provider was requested but no credentials were configured; the run continued deterministically.")
    if analysis.provider.status == "failed":
        items.append(f"The vision provider failed: {analysis.provider.error or 'unknown error'}")
    if analysis.semantic and analysis.semantic.uncertainties:
        items.extend(analysis.semantic.uncertainties)
    return list(dict.fromkeys(item.strip() for item in items if item.strip()))


def _limitations(analysis: AnalysisResult, loaded: LoadedImage) -> list[str]:
    items = [
        "Measurements come from a bounded-size RGB copy of the image; very fine detail below that resolution is not measured.",
        "The engine is deterministic and does not train on, memorise or reproduce the reference image.",
        "No identity recognition is performed; detected faces are reported as regions only.",
    ]
    if loaded.has_alpha:
        items.append("Transparency was composited over white for pixel analysis; the exported reference preserves alpha.")
    if loaded.is_animated:
        items.append(f"Only the first frame of this {loaded.frame_count}-frame animation was analysed.")
    if loaded.orientation_tag and loaded.orientation_tag != 1:
        items.append(
            f"EXIF orientation tag {loaded.orientation_tag} was applied before analysis; the reference asset is stored upright."
        )
    if analysis.provider.status in ("not_configured", "failed"):
        items.append("Semantic coverage is incomplete; the prompt explicitly tells the generator to take identity from the reference.")
    if analysis.quality.overall not in ("excellent", "good"):
        items.append(f"Quality limits prompt confidence: {analysis.quality.overall}.")
    return list(dict.fromkeys(items))


def _knowledge_query(analysis: AnalysisResult) -> str:
    parts = [
        analysis.style.primary,
        analysis.lighting.light_quality,
        analysis.lighting.key_light_direction,
        analysis.composition.framing,
        analysis.camera.apparent_focal_length,
        analysis.colors.grading_style,
        analysis.quality.overall,
    ]
    if analysis.semantic:
        parts.extend(
            [
                analysis.semantic.main_subject or "",
                analysis.semantic.scene_description or "",
                analysis.semantic.materials_textures or "",
                analysis.semantic.photography_style or "",
            ]
        )
    return " ".join(p for p in parts if p)


def _knowledge(
    analysis: AnalysisResult,
    *,
    enabled: bool,
    limit: int,
    user_root: Path | None = None,
) -> tuple[list[Any], dict[str, Any]]:
    if not enabled:
        return [], {}
    kb = KnowledgeBase(user_root=user_root)
    references = kb.search(_knowledge_query(analysis), limit=limit)
    playbook = kb.playbook(analysis.style.primary)
    return references, playbook


def _coerce_semantic(
    semantic: SemanticResult | dict[str, Any] | None,
) -> SemanticResult | None:
    if semantic is None:
        return None
    if isinstance(semantic, SemanticResult):
        return semantic
    if isinstance(semantic, dict):
        return normalize_semantic(semantic, source=str(semantic.get("source") or "agent"))
    raise TypeError("semantic must be a SemanticResult, a dict, or None")


def _provider_requested() -> bool | None:
    """Read the explicit opt-in switch.

    ``None`` means "ask the environment"; unset means off so an analysis never
    silently makes a network call just because credentials happen to exist.
    """

    raw = os.getenv("REA_IMAGE_VLM", "").strip().lower()
    if not raw:
        return False
    if raw in ("1", "true", "yes", "on"):
        return True
    if raw in ("0", "false", "no", "off"):
        return False
    if raw == "auto":
        return None
    LOG.warning("ignoring unknown REA_IMAGE_VLM=%r; expected on, off or auto", raw)
    return False


def run_analysis(
    image_path: str | Path,
    *,
    options: AnalysisOptions | None = None,
    settings: Settings | None = None,
) -> AnalysisRun:
    """Analyse one image and return the typed bundle plus pixel data."""

    options = options or AnalysisOptions()
    settings = settings or get_settings()
    path = Path(image_path).expanduser()

    LOG.info("loading image: %s", path)
    loaded = load_image(path, max_side=options.max_side)
    LOG.info("image %dx%d (%s), analysis copy %dx%d", loaded.width, loaded.height, loaded.format, loaded.analysis_width, loaded.analysis_height)

    metadata, metadata_evidence = analyze_metadata(loaded)

    semantic = _coerce_semantic(options.semantic)
    provider_result = ProviderResult(requested=False, status="skipped")

    if semantic is None:
        requested = options.use_provider
        if requested is None:
            requested = _provider_requested()
        config = options.provider_config
        config_error: str | None = None
        try:
            if requested is None:
                config = config or ProviderConfig.from_env(required=False)
                requested = config is not None
            elif requested and config is None:
                config = ProviderConfig.from_env(required=False)
        except ConfigError as exc:
            config_error = str(exc)
            requested = False
        if requested:
            LOG.info("requesting semantic vision pass")
            semantic, provider_result = run_semantic_provider(loaded.path, config, requested=True)
            if provider_result.status == "ok":
                LOG.info("semantic pass complete (%s)", provider_result.model)
            else:
                LOG.warning("semantic pass unavailable: %s", provider_result.error)
        elif config_error:
            LOG.warning("vision provider is misconfigured: %s", config_error)
            provider_result = ProviderResult(requested=True, status="not_configured", error=config_error)
        else:
            provider_result = ProviderResult(requested=False, status="skipped")
    else:
        LOG.info("using supplied semantic description (%s)", semantic.source)
        provider_result = ProviderResult(
            requested=False,
            status="ok",
            provider=semantic.source,
            model=None,
            cached=False,
        )

    if semantic is not None:
        semantic.source = semantic.source or "agent"

    LOG.info("measuring subject and saliency")
    subject, subject_evidence, subject_extras = analyze_subject(
        loaded.analysis_rgb,
        semantic_box=semantic.subject_box if semantic else None,
    )
    mask = subject_extras.get("mask")

    LOG.info("measuring composition")
    composition, composition_evidence, composition_extras = analyze_composition(
        loaded.analysis_rgb,
        subject,
        mask,
        subject_extras.get("saliency"),
        face_count=subject.face_count,
    )
    composition_extras["subject_mask"] = mask

    LOG.info("measuring colour")
    colors, color_evidence, color_extras = analyze_colors(loaded.analysis_rgb)

    LOG.info("measuring lighting")
    lighting, lighting_evidence, lighting_extras = analyze_lighting(
        loaded.analysis_rgb,
        subject,
        mask,
        colors=colors,
    )

    LOG.info("measuring camera and perspective")
    camera, camera_evidence, camera_extras = analyze_camera(
        loaded.analysis_rgb,
        subject,
        composition,
        composition_extras,
        metadata.exif,
    )

    LOG.info("measuring background")
    background, background_evidence, background_extras = analyze_background(
        loaded.analysis_rgb,
        subject,
        mask,
    )

    LOG.info("measuring image quality")
    quality, quality_evidence, quality_extras = analyze_quality(loaded.analysis_rgb, camera)

    LOG.info("scoring photographic style")
    style, style_evidence = analyze_style(
        metadata,
        subject,
        composition,
        camera,
        lighting,
        background,
        colors,
        quality,
        semantic,
    )

    analysis = AnalysisResult(
        source=_source_info(loaded),
        metadata=metadata,
        subject=subject,
        composition=composition,
        camera=camera,
        lighting=lighting,
        background=background,
        colors=colors,
        quality=quality,
        style=style,
        semantic=semantic,
        provider=provider_result,
    )

    evidence = (
        metadata_evidence
        + subject_evidence
        + composition_evidence
        + color_evidence
        + lighting_evidence
        + camera_evidence
        + background_evidence
        + quality_evidence
        + style_evidence
        + _semantic_evidence(semantic)
    )
    analysis.evidence = _dedupe_evidence(evidence)
    analysis.contradictions = _contradictions(analysis, {"composition": composition_extras, "camera": camera_extras})
    analysis.uncertainties = _base_uncertainties(analysis)

    references, playbook = _knowledge(
        analysis,
        enabled=options.knowledge,
        limit=options.knowledge_limit,
    )
    analysis.knowledge = references

    LOG.info("generating reconstruction prompt")
    prompt: PromptResult = generate_prompt(
        analysis,
        knowledge=playbook,
        extra_features=options.extra_features,
        mode=options.prompt_mode,
    )
    prompt.quality = check_prompt(analysis, prompt)
    analysis.prompt = prompt

    analysis.limitations = _limitations(analysis, loaded)

    extras: dict[str, Any] = {
        "subject": subject_extras,
        "composition": composition_extras,
        "colors": color_extras,
        "lighting": lighting_extras,
        "camera": camera_extras,
        "background": background_extras,
        "quality": quality_extras,
        "playbook": playbook,
    }
    bundle = Bundle(analysis=analysis)
    LOG.info(
        "analysis complete: style=%s, prompt=%d/100, evidence=%d, contradictions=%d",
        analysis.style.primary,
        analysis.prompt.quality.score,
        len(analysis.evidence),
        len(analysis.contradictions),
    )
    return AnalysisRun(bundle=bundle, loaded=loaded, extras=extras)


def analyse_image(
    image_path: str | Path,
    *,
    max_side: int = 1600,
    semantic: SemanticResult | dict[str, Any] | None = None,
    use_provider: bool | None = None,
    provider_config: ProviderConfig | None = None,
    knowledge: bool = True,
    knowledge_limit: int = 5,
    extra_features: str | None = None,
    prompt_mode: str = "text",
) -> AnalysisRun:
    """Convenience wrapper used by the CLI, MCP server and tests."""

    return run_analysis(
        image_path,
        options=AnalysisOptions(
            max_side=max_side,
            semantic=_coerce_semantic(semantic),
            use_provider=use_provider,
            provider_config=provider_config,
            knowledge=knowledge,
            knowledge_limit=knowledge_limit,
            extra_features=extra_features,
            prompt_mode=prompt_mode,
        ),
    )
