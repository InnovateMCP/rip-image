"""Prompt quality checks: section coverage, contradictions and model syntax."""

from __future__ import annotations

import re

from ..models import AnalysisResult, PromptQuality, PromptResult

REQUIRED_SECTIONS = [
    "main_subject", "subject_identity", "placement_scale", "composition",
    "camera_angle", "lens_perspective", "lighting", "shadows", "background",
    "color_palette", "color_grade", "materials_texture", "depth_of_field",
    "image_quality", "aspect_ratio", "reference_fidelity",
]

MODEL_SYNTAX = [
    (r"--(?:ar|v|style|chaos|stylize|no|seed)\b", "Midjourney/CLI flag"),
    (r"::\s*\d", "Stable Diffusion prompt weighting"),
    (r"\((?:[^()]*:\s*\d+(?:\.\d+)?)\)", "parenthesised prompt weighting"),
    (r"\[[^\]]*:\s*\d+(?:\.\d+)?\]", "scheduled prompt syntax"),
    (r"\b(?:masterpiece|best quality|8k|ultra-detailed|award-winning)\b", "generic AI quality filler"),
]


def check_prompt(analysis: AnalysisResult, prompt: PromptResult) -> PromptQuality:
    issues: list[str] = []
    warnings: list[str] = []
    coverage: dict[str, bool] = {}
    text = prompt.universal
    low = text.lower()

    for key in REQUIRED_SECTIONS:
        present = bool(prompt.sections.get(key, "").strip())
        coverage[key] = present
        if not present:
            issues.append(f"missing prompt section: {key}")

    if not analysis.semantic:
        issues.append(
            "no semantic subject description: subject identity relies on the reference image"
            if prompt.mode == "reference"
            else "no semantic subject description: supply subject and scene details for a complete text-to-image prompt"
        )
    if len(text) < 700:
        issues.append("prompt is too short to describe the scene comprehensively")
    if len(text) > 6000:
        warnings.append("prompt is unusually long; some models may truncate it")
    if re.search(r"\b(?:TODO|TBD|placeholder|lorem ipsum)\b", low):
        issues.append("prompt contains placeholder text")
    if re.search(r"[\[\{]", text):
        warnings.append("prompt contains bracket characters that some models interpret as weighting syntax")

    for pattern, label in MODEL_SYNTAX:
        if re.search(pattern, text, flags=re.I):
            issues.append(f"universal prompt contains model-specific syntax: {label}")

    if analysis.metadata.aspect_ratio not in text:
        issues.append("aspect ratio is not stated in the prompt")
    if analysis.lighting.key_light_direction.lower() not in low and not (
        analysis.semantic and analysis.semantic.light_direction and analysis.semantic.light_direction.lower()[:30] in low
    ):
        warnings.append("key-light direction may be missing or paraphrased")
    if prompt.mode == "reference" and "reference" not in low:
        issues.append("prompt lacks an explicit reference-fidelity instruction")
    elif prompt.mode == "text" and "single photographic image" not in low:
        issues.append("prompt lacks a single-image framing instruction")
    if analysis.composition.rule_of_thirds.startswith("no stable") and "no stable" in low:
        warnings.append("composition could not be anchored to a subject region")

    score = 100
    score -= 14 * len([i for i in issues if i.startswith("missing prompt section")])
    score -= 18 if any("no semantic subject" in i for i in issues) else 0
    score -= 12 if any("too short" in i for i in issues) else 0
    score -= 15 if any("placeholder" in i for i in issues) else 0
    score -= 8 * len([i for i in issues if "model-specific syntax" in i])
    score -= 8 if any("aspect ratio is not" in i for i in issues) else 0
    score -= 10 if any("reference-fidelity" in i for i in issues) else 0
    score -= 3 * len(warnings)
    score = max(0, min(100, score))

    return PromptQuality(
        score=score,
        passed=score >= 75 and not any("placeholder" in i for i in issues),
        issues=issues,
        warnings=warnings,
        coverage=coverage,
    )
