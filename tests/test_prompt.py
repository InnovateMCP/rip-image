from __future__ import annotations

import re

from rea_image.analysis.pipeline import analyse_image


def test_universal_prompt_covers_every_required_section(analysed):
    prompt = analysed.analysis.prompt
    assert all(prompt.quality.coverage.values())
    assert prompt.quality.passed is True
    assert prompt.quality.score >= 90
    assert len(prompt.universal) >= 700
    for key in (
        "subject_identity",
        "placement_scale",
        "composition",
        "camera_angle",
        "lens_perspective",
        "lighting",
        "shadows",
        "background",
        "color_palette",
        "color_grade",
        "materials_texture",
        "depth_of_field",
        "image_quality",
        "aspect_ratio",
        "reference_fidelity",
    ):
        assert prompt.sections[key].strip()


def test_universal_prompt_is_model_independent(analysed):
    prompt = analysed.analysis.prompt
    text = prompt.universal
    assert prompt.mode == "text"
    assert "--ar" not in text
    assert "::" not in text
    assert not re.search(r"\b(?:masterpiece|best quality|8k|ultra-detailed)\b", text, re.I)
    assert "3:4" in text
    assert "reference image" not in text.lower()
    assert "from the reference" not in text.lower()
    assert "terracotta" in text.lower()


def test_negative_prompt_is_specific(analysed):
    negative = analysed.analysis.prompt.negative
    assert "different subject" in negative
    assert "changed aspect ratio" in negative
    assert "artificial bokeh" in negative
    assert len(negative) > 100


def test_adaptations_are_present(analysed):
    adaptations = analysed.analysis.prompt.adaptations
    assert set(adaptations) == {"midjourney", "stable_diffusion", "flux_dalle_gemini", "concise"}
    assert adaptations["midjourney"].rstrip().endswith("--ar 3:4")
    assert "Positive prompt:" in adaptations["stable_diffusion"]
    assert "Negative prompt:" in adaptations["stable_diffusion"]
    assert "terracotta" in adaptations["concise"]


def test_deterministic_prompt_scores_lower_and_warns(sample_image, analysed):
    run = analyse_image(sample_image, use_provider=False)
    deterministic = run.analysis.prompt
    assert deterministic.quality.score < analysed.analysis.prompt.quality.score
    assert any("no semantic subject" in issue for issue in deterministic.quality.issues)
    assert "single photographic image" in deterministic.universal.lower()
    assert "reference image" not in deterministic.universal.lower()


def test_reference_mode_retains_reference_instructions(sample_image, semantic_dict):
    run = analyse_image(sample_image, semantic=semantic_dict, use_provider=False, prompt_mode="reference")
    assert run.analysis.prompt.mode == "reference"
    assert "reference image" in run.analysis.prompt.universal.lower()
    assert run.analysis.prompt.quality.passed is True


def test_prompt_has_no_placeholder_text(analysed):
    low = analysed.analysis.prompt.universal.lower()
    for word in ("todo", "tbd", "placeholder", "lorem ipsum", "n/a"):
        assert word not in low


def test_negative_prompt_skips_missing_rim_light_when_absent(analysed):
    from rea_image.prompt.engine import build_negative

    a = analysed.analysis.model_copy(deep=True)
    for text in ("no distinct rim light", "subject edges fall into shadow; no rim light", "not detected"):
        a.lighting.rim_light = text
        neg = build_negative(a)
        assert "missing rim light" not in neg
    a.lighting.rim_light = "bright edge / rim light visible around the subject"
    assert "missing rim light" in build_negative(a)


def test_extra_features_included_in_prompt(sample_image, semantic_dict):
    run = analyse_image(
        sample_image,
        semantic=semantic_dict,
        use_provider=False,
        extra_features="warm golden hour sunbeams and falling autumn leaves",
    )
    prompt = run.analysis.prompt
    assert prompt.extra_features == "warm golden hour sunbeams and falling autumn leaves"
    assert "extra_features" in prompt.sections
    assert "golden hour sunbeams" in prompt.universal
    assert "golden hour sunbeams" in prompt.adaptations["concise"]
    assert "golden hour sunbeams" in prompt.adaptations["midjourney"]
    assert prompt.quality.passed is True
