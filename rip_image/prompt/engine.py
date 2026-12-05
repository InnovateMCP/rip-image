"""Reconstruction prompt engine.

The universal prompt is natural-language prose with no model-specific flags.
Measured geometry and EXIF-backed facts are stated directly; heuristics are
phrased as apparent qualities; semantic fields are attributed to a sighted
reader in the analysis, not to the image itself.
"""

from __future__ import annotations

import re
from typing import Any

from ..models import AnalysisResult, PromptResult

STYLE_NOUNS = {
    "portrait photography": "portrait photograph",
    "commercial / product photography": "commercial product photograph",
    "editorial photography": "editorial photograph",
    "fashion photography": "fashion photograph",
    "cinematic still": "cinematic still",
    "architectural photography": "architectural photograph",
    "landscape photography": "landscape photograph",
    "lifestyle photography": "lifestyle photograph",
    "documentary photography": "documentary photograph",
    "minimalist photography": "minimalist photograph",
    "food photography": "food photograph",
    "still-life photography": "still-life photograph",
    "beauty / editorial photography": "beauty editorial photograph",
}


def _clean_sentence(text: str | None) -> str | None:
    if not text:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    text = text.rstrip(".")
    return text or None


def _sentence(text: str) -> str:
    text = text.strip()
    if not text:
        return ""
    if text[0].islower():
        text = text[0].upper() + text[1:]
    if text[-1] not in ".!?":
        text += "."
    return text


def _join_sentences(parts: list[str | None]) -> str:
    return " ".join(_sentence(p) for p in parts if p and p.strip())


def _ratio_words(value: float, low: float, high: float) -> str:
    if value < low:
        return "low"
    if value > high:
        return "high"
    return "moderate"


def _text_mode(mode: str) -> bool:
    return mode != "reference"


def _placement(center: list[float] | None, mode: str = "text") -> tuple[str, str]:
    if not center:
        if _text_mode(mode):
            return "centred in the frame", "at the measured subject scale"
        return "the subject in the reference position", "the reference scale"
    cx, cy = center
    if cx < 0.38:
        h = f"in the left third, about {cx * 100:.0f}% from the left edge"
    elif cx > 0.62:
        h = f"in the right third, about {(1 - cx) * 100:.0f}% from the right edge"
    elif cx < 0.47:
        h = f"slightly left of centre, about {cx * 100:.0f}% from the left edge"
    elif cx > 0.53:
        h = f"slightly right of centre, about {cx * 100:.0f}% from the left edge"
    else:
        h = "centred horizontally"
    if cy < 0.38:
        v = f"in the upper third, about {cy * 100:.0f}% from the top edge"
    elif cy > 0.62:
        v = f"in the lower third, about {cy * 100:.0f}% from the top edge"
    elif cy < 0.47:
        v = "slightly above the vertical centre"
    elif cy > 0.53:
        v = "slightly below the vertical centre"
    else:
        v = "centred vertically"
    return h, v


def _subject_anchor(a: AnalysisResult, mode: str = "text") -> str:
    if a.semantic and a.semantic.main_subject:
        return _clean_sentence(a.semantic.main_subject) or "the primary subject"
    if _text_mode(mode):
        return "a single primary subject"
    return "the primary subject of the reference image"


def _style_noun(a: AnalysisResult) -> str:
    return STYLE_NOUNS.get(a.style.primary, f"{a.style.primary} image")


def _palette_text(a: AnalysisResult) -> str:
    dom = a.colors.dominant_colors
    if not dom:
        return "the measured palette"
    main = ", ".join(f"{s.name} {s.hex} at about {s.share * 100:.0f}%" for s in dom)
    text = f"dominant palette {main}"
    if a.colors.secondary_colors:
        text += "; secondary " + ", ".join(f"{s.name} {s.hex}" for s in a.colors.secondary_colors)
    if a.colors.accent_colors:
        text += "; accent " + ", ".join(f"{s.name} {s.hex}" for s in a.colors.accent_colors)
    return text


def _saturation_word(value: float) -> str:
    if value < 0.06:
        return "near-monochrome"
    if value < 0.18:
        return "muted"
    if value > 0.46:
        return "highly saturated"
    return "naturally saturated"


def _contrast_word(value: float) -> str:
    if value < 0.14:
        return "low contrast"
    if value > 0.28:
        return "high contrast"
    return "moderate contrast"


def _light_quality(a: AnalysisResult) -> str:
    return a.semantic.light_quality if a.semantic and a.semantic.light_quality else a.lighting.light_quality


def _light_direction(a: AnalysisResult) -> str:
    if a.semantic and a.semantic.light_direction:
        return _clean_sentence(a.semantic.light_direction) or a.lighting.key_light_direction
    return a.lighting.key_light_direction


def _camera_angle(a: AnalysisResult) -> str:
    if a.semantic and a.semantic.camera_angle:
        return _clean_sentence(a.semantic.camera_angle) or a.camera.angle
    return a.camera.angle


def _lens(a: AnalysisResult) -> str:
    parts = [a.camera.apparent_focal_length]
    if a.camera.focal_length_class != "unknown" and "EXIF" not in a.camera.apparent_focal_length:
        parts.append(f"apparent {a.camera.focal_length_class} field of view")
    parts.append(a.camera.perspective)
    if a.camera.distortion and "minimal" not in a.camera.distortion:
        parts.append(a.camera.distortion)
    return "; ".join(dict.fromkeys(p for p in parts if p))


def _background_objects(a: AnalysisResult) -> str | None:
    objects: list[str] = []
    if a.semantic:
        objects.extend(a.semantic.background_objects)
        if a.semantic.secondary_subjects:
            objects.extend(a.semantic.secondary_subjects)
    objects = list(dict.fromkeys(o.strip() for o in objects if o and o.strip()))
    if not objects:
        return None
    return "Visible secondary elements in the background: " + ", ".join(objects)


def _semantic_or_none(a: AnalysisResult, field: str) -> str | None:
    if not a.semantic:
        return None
    value = getattr(a.semantic, field, None)
    if isinstance(value, str):
        return _clean_sentence(value)
    return None


def _article(noun: str) -> str:
    return "An" if noun.strip()[:1].lower() in ("a", "e", "i", "o", "u") else "A"


def build_sections(
    a: AnalysisResult,
    knowledge: dict[str, Any] | None = None,
    extra_features: str | None = None,
    mode: str = "text",
) -> dict[str, str]:
    knowledge = knowledge or {}
    extra = _clean_sentence(extra_features)
    text_mode = _text_mode(mode)
    sem = a.semantic
    subject = _subject_anchor(a, mode=mode)
    style_noun = _style_noun(a)
    h_pos, v_pos = _placement(a.subject.center, mode=mode)
    area_pct = max(1.0, a.subject.area_share * 100)

    terms = [t for t in knowledge.get("terms", []) if t and t.lower() not in style_noun.lower()]
    term_phrase = f" with {', '.join(terms[:3])}" if terms else ""

    opening = f"{_article(style_noun)} {style_noun} of {subject}{term_phrase}."
    if sem and sem.main_subject:
        main_subject = opening
    elif text_mode:
        main_subject = (
            f"{_article(style_noun)} {style_noun} featuring a single primary subject positioned {h_pos} and {v_pos}, "
            f"occupying roughly {area_pct:.0f}% of the frame."
        )
    else:
        main_subject = (
            f"{_article(style_noun)} {style_noun} reconstruction of the reference image. "
            "The primary subject, its identity, pose and appearance must come from the reference image itself."
        )

    identity_parts: list[str] = []
    if sem:
        if sem.subject_appearance:
            identity_parts.append(_clean_sentence(sem.subject_appearance) or "")
        if sem.subject_pose:
            identity_parts.append(_clean_sentence(sem.subject_pose) or "")
        if sem.clothing_accessories:
            identity_parts.append(_clean_sentence(sem.clothing_accessories) or "")
        if sem.objects_relationships:
            identity_parts.append(_clean_sentence(sem.objects_relationships) or "")
    if text_mode:
        identity_parts.append(
            "Render the subject with natural proportions, clear posture, and consistent surface detail"
        )
    else:
        identity_parts.append(
            "Preserve the subject's exact visible proportions, features, pose and material character from the reference; do not substitute a different person or object"
        )
    identity = _join_sentences(identity_parts)

    placement = _join_sentences(
        [
            f"Place the subject {h_pos} and {v_pos}",
            (
                f"The subject occupies approximately {area_pct:.0f}% of the frame area"
                if text_mode
                else f"The subject occupies approximately {area_pct:.0f}% of the frame area, matching the reference scale"
            ),
            f"Use {a.composition.framing}",
            (
                ("the subject is cropped by a frame edge" if text_mode else "the subject is cropped by a frame edge as in the reference")
                if "cropped by" in a.composition.crop
                else "keep the subject fully inside the frame"
            ),
        ]
    )

    composition_parts = [
        f"Compose for a {a.metadata.orientation} frame at {a.metadata.aspect_ratio}",
        a.composition.rule_of_thirds,
        f"Symmetry reads as {a.composition.symmetry} with a score of {a.composition.symmetry_score:.2f}",
        f"Keep roughly {a.composition.negative_space * 100:.0f}% of the frame as quiet negative space",
        f"Visual balance: {a.composition.balance}",
    ]
    if a.composition.horizon:
        composition_parts.append(f"Horizon placement: {a.composition.horizon}")
    if a.composition.leading_lines:
        composition_parts.append("Preserve the leading diagonal lines and their direction")
    composition_parts.append(a.composition.depth_layers)
    composition = _join_sentences(composition_parts)

    angle_parts = [
        f"Camera angle: {_camera_angle(a)}",
        a.camera.camera_height,
        f"Horizon roll is about {a.camera.roll_degrees:.1f} degrees",
    ]
    if a.camera.exif_summary:
        angle_parts.insert(0, f"Confirmed camera and exposure metadata: {a.camera.exif_summary}")
    camera = _join_sentences(angle_parts)

    lens_parts = [
        f"Apparent lens character: {_lens(a)}",
        f"Depth of field: {a.camera.depth_of_field}",
        a.camera.focus_plane,
    ]
    if a.semantic and a.semantic.lens_appearance:
        lens_parts.insert(1, f"Visible lens behaviour: {_clean_sentence(a.semantic.lens_appearance)}")
    if a.camera.focal_length_35mm_exif:
        lens_parts.append("Use the EXIF-confirmed focal length as the authoritative lens statement")
    else:
        lens_parts.append("Do not force a specific focal length; preserve the apparent perspective and depth-of-field behaviour")
    lens = _join_sentences(lens_parts)

    lighting_parts = [
        f"Key light comes {_light_direction(a)}",
        f"Lighting pattern reads as {a.lighting.lighting_pattern}",
        f"Lit-to-shadow ratio is about {a.lighting.contrast_ratio}"
        + (f", approximately {a.lighting.contrast_stops:.1f} stops" if a.lighting.contrast_stops is not None else ""),
        _light_quality(a),
        a.lighting.fill,
        f"Ambient level: {a.lighting.ambient_light}",
    ]
    if a.lighting.rim_light and "not detected" not in a.lighting.rim_light and "no distinct" not in a.lighting.rim_light:
        lighting_parts.append(a.lighting.rim_light)
    if a.semantic and a.semantic.light_sources:
        lighting_parts.append("Visible or implied sources: " + ", ".join(a.semantic.light_sources))
    lighting_parts.append(f"Apparent light colour: {a.lighting.color_temperature}"
                          + (f", around {a.lighting.temperature_kelvin_estimate} K as an estimate" if a.lighting.temperature_kelvin_estimate else ""))
    lighting = _join_sentences(lighting_parts)

    shadows = _join_sentences(
        [
            a.lighting.shadow_direction,
            f"Shadow character: {a.lighting.shadow_softness}; {a.lighting.shadow_length}",
            f"Highlight clipping is {a.lighting.clipped_highlights_pct:.1f}% and shadow clipping is {a.lighting.clipped_shadows_pct:.1f}%",
            a.lighting.highlights,
            f"Reflections: {a.lighting.reflections}",
        ]
    )

    background_parts: list[str] = []
    if sem and sem.scene_description:
        background_parts.append(_clean_sentence(sem.scene_description) or "")
    elif text_mode:
        background_parts.append("Keep the background consistent with the palette, texture, and depth described below")
    else:
        background_parts.append("Recreate the background visible in the reference without replacing the setting")
    background_parts.extend(
        [
            f"Background palette: {', '.join(f'{s.name} {s.hex}' for s in a.background.palette[:3])}",
            f"Background texture: {a.background.texture}",
            f"Background complexity: {a.background.complexity}",
            f"Background depth: {a.background.depth}",
            f"Background gradient: {a.background.gradient}",
            f"Subject-to-background separation: {a.background.separation}",
        ]
    )
    objects = _background_objects(a)
    if objects:
        background_parts.append(objects)
    background = _join_sentences(background_parts)

    palette = _join_sentences(
        [
            _palette_text(a),
            f"Colour temperature reads as {a.colors.color_temperature}; white balance appears {a.colors.white_balance}",
            f"Tonal tint: {a.colors.shadow_tint} shadows and {a.colors.highlight_tint} highlights",
        ]
    )

    grade = _join_sentences(
        [
            f"Apply a {a.colors.grading_style}",
            f"Use {_saturation_word(a.colors.saturation)} colour with {_contrast_word(a.colors.contrast)}",
            a.colors.tonal_style,
            f"Black point {a.colors.black_point:.0f} and white point {a.colors.white_point:.0f} on a 0 to 100 lightness scale",
            "Keep the grade consistent across the whole frame; do not introduce a different LUT or a split tone that is not measured",
        ]
    )

    materials_parts: list[str] = []
    if sem and sem.materials_textures:
        materials_parts.append(_clean_sentence(sem.materials_textures) or "")
    materials_parts.append(
        "Preserve the visible surface response of every material: skin, fabric weave, metal, glass, stone, wood, food or packaging as applicable"
    )
    materials_parts.append(
        "Materials must react plausibly to the measured light direction, with realistic highlights and micro-texture rather than a generic glossy finish"
        if text_mode
        else "Materials must react plausibly to the measured light direction, with highlights and micro-texture matching the reference rather than a generic glossy finish"
    )
    if sem and sem.clothing_accessories:
        materials_parts.append(f"Wardrobe and worn materials: {_clean_sentence(sem.clothing_accessories)}")
    materials = _join_sentences(materials_parts)

    dof = _join_sentences(
        [
            f"Depth of field reads as {a.camera.depth_of_field}",
            f"Focus plane: {a.camera.focus_plane}",
            a.background.depth,
            f"Approximately {a.camera.in_focus_area * 100:.0f}% of the frame is in the sharp focus band",
            (
                "Keep the background blur smooth and natural at this focal depth; avoid artificial bokeh or over-sharpening"
                if text_mode
                else "Preserve the amount and distribution of background blur; do not add artificial bokeh or sharpen the background beyond the reference"
            ),
        ]
    )

    quality = _join_sentences(
        [
            f"Image quality: {a.quality.sharpness}",
            f"Noise and grain: {a.quality.noise}; {a.quality.grain}",
            f"Compression character: {a.quality.compression_artifacts}",
            f"Dynamic range: {a.quality.dynamic_range:.2f} across the measured lightness range",
            f"Overall quality target: {a.quality.overall}",
            (
                "Render natural photographic detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish"
                if text_mode
                else "Match the reference's level of detail; do not add artificial sharpening, denoising, HDR glow or a painterly finish"
            ),
        ]
    )

    aspect = _join_sentences(
        [
            f"Use a {a.metadata.aspect_ratio} {a.metadata.orientation} aspect ratio",
            (
                f"Target frame proportions are {a.metadata.width} by {a.metadata.height} pixels"
                if text_mode
                else f"Reference dimensions are {a.metadata.width} by {a.metadata.height} pixels"
            ),
            "Keep full-bleed framing and do not add letterboxing or extra borders",
        ]
    )

    if text_mode:
        fidelity_parts = [
            "Maintain consistent perspective, lighting direction, shadow placement, colour palette and tonal grade across the entire scene",
            "Keep the visual hierarchy, proportions and relative positions of all elements coherent",
            (
                "Include only the requested extra features while keeping the rest of the scene cohesive"
                if extra
                else "Avoid unrelated extra objects, duplicate subjects, invented watermarks or text overlays"
            ),
            "Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or split frame",
        ]
    else:
        fidelity_parts = [
            "Use the reference image as the authoritative source for subject identity, pose, placement, scale, crop, lighting direction, background layout, colour palette and grade",
            "Preserve the visual hierarchy and the relative positions and sizes of all objects",
            (
                "Do not remove, duplicate or substitute existing objects, people, text, logos or scenery; only add the requested extra features"
                if extra
                else "Do not add, remove, duplicate or substitute objects, people, text, logos or scenery"
            ),
            "Do not change the framing, camera angle or aspect ratio",
            "If a property is not specified above, follow the reference rather than inventing detail",
            "Render a single photographic image, not a collage, illustration, UI mock-up, contact sheet or text overlay",
        ]
        if not sem:
            fidelity_parts.append(
                "No semantic subject description was available for this run; the reference image itself must supply the subject, and no different person or object may be invented"
            )
    fidelity = _join_sentences(fidelity_parts)

    sections = {
        "main_subject": main_subject,
        "subject_identity": identity,
        "placement_scale": placement,
        "composition": composition,
        "camera_angle": camera,
        "lens_perspective": lens,
        "lighting": lighting,
        "shadows": shadows,
        "background": background,
        "color_palette": palette,
        "color_grade": grade,
        "materials_texture": materials,
        "depth_of_field": dof,
        "image_quality": quality,
        "aspect_ratio": aspect,
        "reference_fidelity": fidelity,
    }
    if extra:
        sections["extra_features"] = _sentence(f"Requested extra features to add to the image: {extra}")
    return sections


def build_universal(sections: dict[str, str]) -> str:
    order = [
        "main_subject", "subject_identity", "placement_scale", "composition",
        "camera_angle", "lens_perspective", "lighting", "shadows", "background",
        "color_palette", "color_grade", "materials_texture", "depth_of_field",
        "image_quality", "aspect_ratio", "extra_features", "reference_fidelity",
    ]
    paragraphs = [sections[key].strip() for key in order if sections.get(key, "").strip()]
    return "\n\n".join(paragraphs).strip() + "\n"


NEGATIVE_BASE = [
    "different subject", "substituted person", "extra people", "extra objects", "duplicated subject",
    "changed pose", "changed clothing", "changed background", "altered crop", "changed aspect ratio",
    "wrong lighting direction", "flat lighting", "overexposed highlights", "crushed shadows",
    "plastic skin", "over-smoothed surfaces", "oversaturated colours", "HDR halos",
    "artificial bokeh", "blurry subject", "invented text", "garbled lettering", "watermark",
    "signature", "logo", "collage", "contact sheet", "illustration", "painting", "3D render look",
]


def build_negative(a: AnalysisResult, knowledge: dict[str, Any] | None = None) -> str:
    knowledge = knowledge or {}
    terms: list[str] = []
    terms.extend(NEGATIVE_BASE)
    terms.extend(knowledge.get("negative", []))
    sem = a.semantic
    if sem and sem.text_or_logos:
        terms = [t for t in terms if t not in ("invented text", "garbled lettering", "logo", "watermark", "signature")]
        terms.extend(["misspelled text", "garbled lettering", "invented logo", "extra text"])
    if a.camera.dof_strength >= 0.6:
        terms.extend(["deep focus background", "sharp background"])
    elif a.camera.dof_strength <= 0.2:
        terms.extend(["shallow depth of field", "background blur", "bokeh"])
    if a.colors.tonal_style.startswith("low-key"):
        terms.extend(["flat high-key lighting", "lifted shadows"])
    elif a.colors.tonal_style.startswith("high-key"):
        terms.extend(["dark moody shadows", "underexposed subject"])
    if a.lighting.rim_light and "rim light visible" in a.lighting.rim_light:
        terms.append("missing rim light")
    if a.composition.symmetry_score >= 0.72:
        terms.append("asymmetric composition")
    if a.colors.saturation < 0.12:
        terms.append("vivid saturation")
    if a.metadata.orientation == "portrait":
        terms.append("landscape crop")
    elif a.metadata.orientation == "landscape":
        terms.append("portrait crop")

    seen: set[str] = set()
    out: list[str] = []
    for term in terms:
        key = term.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(term.strip())
    return ", ".join(out) + "\n"


def build_adaptations(
    a: AnalysisResult,
    universal: str,
    negative: str,
    extra_features: str | None = None,
) -> dict[str, str]:
    ratio = a.metadata.aspect_ratio
    mj_ratio = ratio if re.fullmatch(r"\d+:\d+", ratio) else f"{a.metadata.width}:{a.metadata.height}"
    extra = _clean_sentence(extra_features)
    concise = (
        f"{_style_noun(a)} of {_subject_anchor(a)}. "
        f"Subject {_placement(a.subject.center)[0]}, {_placement(a.subject.center)[1]}, occupying about {a.subject.area_share * 100:.0f}% of the frame. "
        f"{a.composition.framing}. Key light {_light_direction(a)}, {a.lighting.contrast_ratio} ratio, {_light_quality(a)}. "
        f"{a.background.texture}; palette {', '.join(f'{s.name} {s.hex}' for s in a.colors.dominant_colors[:3])}. "
        f"{a.camera.depth_of_field}; {a.colors.grading_style}; {a.metadata.aspect_ratio}."
        + (f" Extra features to add: {extra}." if extra else "")
    )
    return {
        "midjourney": universal.rstrip() + f" --ar {mj_ratio}",
        "stable_diffusion": (
            "Positive prompt:\n" + universal.rstrip() +
            "\n\nNegative prompt:\n" + negative.rstrip()
        ),
        "flux_dalle_gemini": universal.rstrip(),
        "concise": concise,
    }


def generate_prompt(
    analysis: AnalysisResult,
    *,
    knowledge: dict[str, Any] | None = None,
    extra_features: str | None = None,
    mode: str = "text",
) -> PromptResult:
    prompt_mode = "reference" if mode == "reference" else "text"
    extra = _clean_sentence(extra_features)
    sections = build_sections(analysis, knowledge, extra_features=extra, mode=prompt_mode)
    universal = build_universal(sections)
    negative = build_negative(analysis, knowledge)
    adaptations = build_adaptations(analysis, universal, negative, extra_features=extra)
    return PromptResult(
        mode=prompt_mode,
        universal=universal,
        negative=negative,
        extra_features=extra,
        sections=sections,
        adaptations=adaptations,
    )
