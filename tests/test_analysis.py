from __future__ import annotations

import re

from rip_image.models import EvidenceCategory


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
    from rip_image.analysis.pipeline import analyse_image

    run = analyse_image(sample_image, use_provider=False)
    a = run.analysis
    assert a.semantic is None
    assert a.provider.status == "skipped"
    assert any("No semantic description" in item for item in a.uncertainties)


def test_offcenter_subject_lighting_has_no_nan_warning(tmp_path):
    import warnings
    import numpy as np
    from PIL import Image
    from rip_image.analysis.lighting import analyze_lighting
    from rip_image.models import SubjectResult

    arr = np.full((200, 200, 3), 20, dtype=np.uint8)
    # Bright gradient inside bottom-right subject only, brightest on lower-right.
    arr[120:180, 120:150] = 140
    arr[120:180, 150:180] = 230
    mask = np.zeros((200, 200), dtype=np.float32)
    mask[120:180, 120:180] = 1.0
    subject = SubjectResult(primary_box=[0.6, 0.6, 0.3, 0.3], area_share=0.09)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result, _, _ = analyze_lighting(arr, subject, mask)
    assert not any("Mean of empty slice" in str(w.message) for w in caught)
    assert result.brightest_quadrant in ("top_right", "bottom_right")


def test_vertical_lines_roll_is_bounded():
    import numpy as np
    from PIL import Image, ImageDraw
    from rip_image.analysis.composition import _line_geometry

    img = Image.new("L", (400, 400), 20)
    draw = ImageDraw.Draw(img)
    # Tilted slightly ~1.6 deg: one line leans right, one leans left around vertical.
    draw.line((120, 20, 110, 380), fill=240, width=4)
    draw.line((280, 20, 270, 380), fill=240, width=4)
    lines = _line_geometry(np.asarray(img))
    assert lines["vertical_count"] >= 2
    assert abs(lines["roll"]) < 10.0


def test_physical_focal_length_not_mislabeled_as_35mm():
    import numpy as np
    from rip_image.analysis.camera import analyze_camera
    from rip_image.models import CompositionResult, ExifInfo, SubjectResult

    rgb = np.full((128, 128, 3), 120, dtype=np.uint8)
    cam, _, _ = analyze_camera(
        rgb,
        SubjectResult(),
        CompositionResult(),
        {},
        ExifInfo(focal_length_mm=4.2),
    )
    assert cam.focal_length_35mm_exif is None
    assert "physical focal length from EXIF" in cam.apparent_focal_length
    assert "35 mm equivalent unknown" in cam.apparent_focal_length


def test_focal_length_contradiction_triggers():
    from rip_image.analysis.pipeline import _contradictions
    from rip_image.models import AnalysisResult, CameraResult, ExifInfo, MetadataResult, SourceInfo

    analysis = AnalysisResult(
        source=SourceInfo(
            filename="x.png", sha256="0" * 64, format="PNG",
            width=100, height=100, analysis_width=100, analysis_height=100, file_size_bytes=10,
        ),
        metadata=MetadataResult(
            file_name="x.png", extension=".png", file_size_bytes=10, format="PNG", mode="RGB",
            width=100, height=100, megapixels=0.01, aspect_ratio="1:1", aspect_decimal=1.0,
            orientation="square", exif_present=True, exif=ExifInfo(focal_length_35mm=24.0),
        ),
        camera=CameraResult(focal_length_class="wide-angle"),
    )
    conflicts = _contradictions(analysis, {"camera": {"visual_focal_class": "short telephoto"}})
    assert any(c.topic == "focal length" for c in conflicts)


def test_thin_image_produces_valid_json(tmp_path):
    import json
    from PIL import Image
    from rip_image.analysis.pipeline import analyse_image
    from rip_image.export.writers import analysis_dict

    path = tmp_path / "strip.png"
    Image.new("RGB", (200, 4), (100, 120, 140)).save(path)
    run = analyse_image(path, use_provider=False)
    dumped = json.dumps(analysis_dict(run.analysis), allow_nan=False)
    assert '"vignette_ratio": 1.0' in dumped
