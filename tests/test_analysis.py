from __future__ import annotations

import re

from rea_image.models import EvidenceCategory


def test_analysis_produces_typed_modules(analysed):
    a = analysed.analysis
    assert a.source.filename == "still_life.png"
    assert a.metadata.width == 1200
    assert a.subject.primary_box is not None
    assert 0 < a.subject.area_share < 1
    assert a.composition.framing
    assert a.camera.angle
    assert a.lighting.key_light_direction
    assert a.background.texture
    assert a.quality.overall
    assert a.style.primary
    assert a.semantic is not None


def test_palette_is_measurable(analysed):
    colors = analysed.analysis.colors
    assert colors.dominant_colors
    assert 0 < len(colors.dominant_colors) <= 6
    for swatch in colors.dominant_colors:
        assert re.fullmatch(r"#[0-9a-f]{6}", swatch.hex)
        assert 0.0 <= swatch.share <= 1.0
        assert len(swatch.rgb) == 3
    assert 0.0 <= colors.saturation <= 1.0
    assert 0.0 <= colors.brightness <= 1.0
    assert 0.0 <= colors.contrast <= 1.0
    assert colors.grading_style
    assert colors.white_balance


def test_composition_geometry(analysed):
    c = analysed.analysis.composition
    assert 0.0 <= c.negative_space <= 1.0
    assert 0.0 <= c.symmetry_score <= 1.0
    assert 0.0 <= c.balance_left_right <= 1.0
    assert 0.0 <= c.balance_top_bottom <= 1.0
    assert any(c.subject_scale.startswith(word) for word in ("small", "medium", "large", "dominant"))
    assert c.rule_of_thirds


def test_lighting_measurements(analysed):
    light = analysed.analysis.lighting
    assert light.key_light_direction
    assert light.light_quality
    assert light.contrast_ratio
    assert 0.0 <= light.clipped_highlights_pct <= 100.0
    assert 0.0 <= light.clipped_shadows_pct <= 100.0
    assert light.shadow_direction


def test_camera_measurements(analysed):
    camera = analysed.analysis.camera
    assert camera.angle
    assert camera.perspective
    assert camera.apparent_focal_length
    assert 0.0 <= camera.dof_strength <= 1.0
    assert 0.0 <= camera.roll_degrees <= 180.0


def test_quality_measurements(analysed):
    quality = analysed.analysis.quality
    assert 0.0 <= quality.sharpness_score <= 1.0
    assert quality.sharpness
    assert quality.noise
    assert quality.overall


def test_evidence_ledger_has_categories_and_sources(analysed):
    a = analysed.analysis
    assert a.evidence
    categories = {item.category for item in a.evidence}
    assert EvidenceCategory.OBSERVED in categories
    assert EvidenceCategory.INFERRED in categories
    assert all(item.claim for item in a.evidence)
    assert all(0.0 <= item.confidence <= 1.0 for item in a.evidence)
    modules = {item.module for item in a.evidence}
    assert {"metadata", "subject", "composition", "colors", "lighting", "camera", "quality", "semantic"} <= modules


def test_semantic_fields_flow_into_result(analysed):
    sem = analysed.analysis.semantic
    assert "terracotta" in sem.main_subject
    assert sem.subject_box == [0.36, 0.22, 0.33, 0.5]
    assert analysed.analysis.uncertainties


def test_no_provider_is_not_fabricated(sample_image):
    from rea_image.analysis.pipeline import analyse_image

    run = analyse_image(sample_image, use_provider=False)
    a = run.analysis
    assert a.semantic is None
    assert a.provider.status == "skipped"
    assert any("No semantic description" in item for item in a.uncertainties)
