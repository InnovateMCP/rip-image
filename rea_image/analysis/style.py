"""Photographic-style reading from measured cues plus an optional semantic reader."""

from __future__ import annotations


from ..models import (
    BackgroundResult, CameraResult, ColorResult, CompositionResult, Evidence,
    EvidenceCategory, LightingResult, MetadataResult, QualityResult, SemanticResult,
    StyleResult, SubjectResult,
)

STYLE_ALIASES = {
    "commercial": "commercial / product photography",
    "product": "commercial / product photography",
    "still life": "still-life photography",
    "portrait": "portrait photography",
    "editorial": "editorial photography",
    "fashion": "fashion photography",
    "cinematic": "cinematic still",
    "film still": "cinematic still",
    "architecture": "architectural photography",
    "architectural": "architectural photography",
    "landscape": "landscape photography",
    "lifestyle": "lifestyle photography",
    "documentary": "documentary photography",
    "street": "documentary photography",
    "minimal": "minimalist photography",
    "food": "food photography",
    "advertising": "commercial / product photography",
    "beauty": "beauty / editorial photography",
}


def _canonical_style(text: str | None) -> str | None:
    if not text:
        return None
    low = text.lower()
    for key, value in STYLE_ALIASES.items():
        if key in low:
            return value
    return None


def analyze_style(
    metadata: MetadataResult,
    subject: SubjectResult,
    composition: CompositionResult,
    camera: CameraResult,
    lighting: LightingResult,
    background: BackgroundResult,
    colors: ColorResult,
    quality: QualityResult,
    semantic: SemanticResult | None,
) -> tuple[StyleResult, list[Evidence]]:
    scores: dict[str, float] = {
        "portrait photography": 0.0,
        "commercial / product photography": 0.0,
        "editorial photography": 0.0,
        "fashion photography": 0.0,
        "cinematic still": 0.0,
        "architectural photography": 0.0,
        "landscape photography": 0.0,
        "lifestyle photography": 0.0,
        "documentary photography": 0.0,
        "minimalist photography": 0.0,
        "food photography": 0.0,
        "still-life photography": 0.0,
    }
    cues: dict[str, list[str]] = {key: [] for key in scores}
    ratio = metadata.aspect_ratio

    if subject.face_count:
        scores["portrait photography"] += 0.48
        cues["portrait photography"].append(f"{subject.face_count} face(s) detected")
        scores["lifestyle photography"] += 0.12
    if camera.dof_strength >= 0.6:
        scores["portrait photography"] += 0.14
        scores["cinematic still"] += 0.08
        scores["fashion photography"] += 0.08
        cues["portrait photography"].append("shallow depth of field")
    if 0.10 <= subject.area_share <= 0.65:
        scores["portrait photography"] += 0.08
        cues["portrait photography"].append(f"subject occupies {subject.area_share:.0%} of the frame")
    if background.complexity.startswith("simple") and subject.face_count == 0:
        scores["commercial / product photography"] += 0.3
        scores["still-life photography"] += 0.2
        cues["commercial / product photography"].append("simple, controlled background")
    if colors.brightness > 0.52 and background.complexity.startswith("simple"):
        scores["commercial / product photography"] += 0.2
        cues["commercial / product photography"].append("bright high-key treatment")
    if quality.sharpness_score >= 0.55 and subject.face_count == 0:
        scores["commercial / product photography"] += 0.12
    if ratio in ("16:9", "21:9", "2.39:1") or metadata.aspect_decimal >= 1.85:
        scores["cinematic still"] += 0.2
        scores["landscape photography"] += 0.1
        cues["cinematic still"].append(f"wide {ratio} aspect ratio")
    if colors.tonal_style.startswith("low-key"):
        scores["cinematic still"] += 0.2
        cues["cinematic still"].append("low-key overall exposure")
    if colors.grading_style.startswith("teal-and-orange"):
        scores["cinematic still"] += 0.3
        cues["cinematic still"].append("teal-and-orange grade")
    if colors.contrast > 0.25 and camera.dof_strength >= 0.5:
        scores["editorial photography"] += 0.18
        scores["fashion photography"] += 0.12
        cues["editorial photography"].append("contrasty treatment with subject separation")
    if composition.symmetry_score >= 0.72 and composition.line_count >= 4 and subject.face_count == 0:
        scores["architectural photography"] += 0.32
        cues["architectural photography"].append("strong symmetry and structured lines")
    if camera.perspective_strength >= 0.35 and subject.face_count == 0:
        scores["architectural photography"] += 0.18
        cues["architectural photography"].append("strong perspective/vanishing geometry")
    if subject.area_share < 0.12 and background.complexity.startswith(("moderate", "complex")):
        scores["landscape photography"] += 0.18
        cues["landscape photography"].append("small subject in a broad scene")
    if ratio in ("3:2", "16:9") and subject.face_count == 0 and camera.dof_strength < 0.5:
        scores["landscape photography"] += 0.12
    if composition.negative_space >= 0.52 and colors.color_count <= 4:
        scores["minimalist photography"] += 0.42
        cues["minimalist photography"].append(f"{composition.negative_space:.0%} negative space, {colors.color_count} main colours")
    if composition.edge_density < 0.12:
        scores["minimalist photography"] += 0.14
        cues["minimalist photography"].append("low visual clutter")
    if lighting.natural_or_artificial.startswith("consistent with daylight") and subject.face_count:
        scores["lifestyle photography"] += 0.2
        cues["lifestyle photography"].append("daylight-like illumination")
    if colors.grading_style in ("natural grade close to source colours", "contrasty natural grade") and camera.dof_strength < 0.6:
        scores["documentary photography"] += 0.16
        scores["lifestyle photography"] += 0.08
        cues["documentary photography"].append("natural colour and deep focus")
    if subject.face_count == 0 and subject.area_share < 0.30 and background.complexity.startswith("simple") and quality.sharpness_score > 0.55:
        scores["still-life photography"] += 0.18
        cues["still-life photography"].append("single inanimate subject, sharp detail")
    if colors.color_temperature == "warm" and colors.saturation > 0.28 and camera.dof_strength >= 0.45 and subject.area_share >= 0.2:
        scores["food photography"] += 0.16
        cues["food photography"].append("warm, saturated close-up with shallow focus")

    semantic_style = _canonical_style(semantic.photography_style if semantic else None)
    if semantic_style:
        scores[semantic_style] = scores.get(semantic_style, 0.0) + 0.75
        cues.setdefault(semantic_style, []).append(f"semantic reader: {semantic.photography_style}")

    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    primary, top_score = ordered[0]
    second, second_score = ordered[1]
    confidence = 0.35 + min(0.42, top_score * 0.45)
    if top_score - second_score < 0.08:
        confidence -= 0.12
    if semantic_style:
        confidence = max(confidence, 0.78)
    confidence = max(0.25, min(0.92, confidence))

    alternatives = [name for name, score in ordered[1:4] if score >= 0.12 and score >= top_score * 0.55][:3]
    mood = semantic.mood if semantic and semantic.mood else None
    if not mood:
        if colors.tonal_style.startswith("low-key"):
            mood = "moody, low-key and controlled"
        elif colors.brightness > 0.64:
            mood = "bright, open and airy"
        elif colors.saturation > 0.42:
            mood = "vivid and energetic"
        else:
            mood = "calm and natural"

    result = StyleResult(
        primary=primary,
        confidence=round(confidence, 2),
        alternatives=alternatives,
        cues=cues.get(primary, [])[:4],
        mood=mood,
        genre_notes=(
            f"Style is inferred from measurable cues, not from a classifier trained on the photographer's intent. "
            f"Secondary possibilities: {', '.join(alternatives) if alternatives else 'none above threshold'}."
        ),
        score_table={name: round(score, 3) for name, score in ordered if score > 0},
    )

    evidence = [
        Evidence(
            claim=f"Photographic style reads as {primary} (confidence {confidence:.0%})",
            value=primary,
            category=EvidenceCategory.OBSERVED if semantic_style else EvidenceCategory.INFERRED,
            confidence=0.8 if semantic_style else round(confidence, 2),
            source="semantic reader + composition/lighting/colour cues" if semantic_style else "heuristic scorer",
            module="style",
        ),
        Evidence(
            claim=f"Style cues: {', '.join(result.cues) if result.cues else 'no single strong cue'}",
            value=result.cues,
            category=EvidenceCategory.INFERRED,
            confidence=0.55,
            source="measured cues",
            module="style",
        ),
        Evidence(
            claim=f"Mood reads as {mood}",
            value=mood,
            category=EvidenceCategory.INFERRED,
            confidence=0.45,
            source="tone, saturation and lighting",
            module="style",
        ),
    ]
    if alternatives:
        evidence.append(
            Evidence(
                claim=f"Alternative styles remain plausible: {', '.join(alternatives)}",
                value=alternatives,
                category=EvidenceCategory.UNCERTAIN,
                confidence=0.35,
                source="scores close to the primary",
                module="style",
            )
        )
    return result, evidence
