from __future__ import annotations

import re

import pytest

from rea_image.analysis.metadata import analyze_metadata
from rea_image.errors import CorruptImageError, InputError, ReaImageError, UnsupportedFormatError
from rea_image.image_io import load_image, save_reference


def test_load_valid_image(sample_image):
    loaded = load_image(sample_image, max_side=800)
    assert loaded.width == 1200
    assert loaded.height == 1600
    assert loaded.analysis_width <= 800
    assert loaded.analysis_height <= 800
    assert loaded.analysis_rgb.ndim == 3
    assert loaded.analysis_rgb.shape[2] == 3
    assert loaded.format == "PNG"
    assert len(loaded.sha256) == 64
    assert loaded.file_size_bytes > 0


def test_unsupported_format(tmp_path):
    path = tmp_path / "not-an-image.txt"
    path.write_text("this is not an image", encoding="utf-8")
    with pytest.raises(UnsupportedFormatError):
        load_image(path)


def test_corrupt_image(tmp_path):
    path = tmp_path / "broken.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    with pytest.raises(ReaImageError):
        load_image(path)


def test_empty_file(tmp_path):
    path = tmp_path / "empty.png"
    path.write_bytes(b"")
    with pytest.raises(CorruptImageError):
        load_image(path)


def test_missing_file(tmp_path):
    with pytest.raises(InputError):
        load_image(tmp_path / "missing.png")


def test_exif_orientation_is_applied(oriented_image):
    loaded = load_image(oriented_image)
    assert loaded.orientation_tag == 6
    assert loaded.orientation == "rotated 90 degrees clockwise"
    assert loaded.orientation_transposed is True
    assert (loaded.width, loaded.height) == (200, 400)
    assert loaded.analysis_rgb.shape[:2] == (400, 200)


def test_metadata_aspect_ratio(oriented_image):
    loaded = load_image(oriented_image)
    metadata, evidence = analyze_metadata(loaded)
    assert metadata.width == 200
    assert metadata.height == 400
    assert metadata.aspect_ratio == "1:2"
    assert metadata.orientation == "portrait"
    assert metadata.megapixels == pytest.approx(0.08, abs=0.01)
    assert any(item.module == "metadata" for item in evidence)


def test_reference_preserves_full_resolution(sample_image, tmp_path):
    loaded = load_image(sample_image, max_side=400)
    target = save_reference(loaded, tmp_path / "assets" / "reference.png")
    assert target.is_file()
    from PIL import Image

    with Image.open(target) as img:
        assert img.size == (1200, 1600)


def test_alpha_composited_over_white(tmp_path):
    from PIL import Image

    path = tmp_path / "alpha.png"
    img = Image.new("RGBA", (64, 64), (255, 0, 0, 0))
    img.save(path)
    loaded = load_image(path)
    assert loaded.has_alpha is True
    assert any("Transparency" in warning for warning in loaded.warnings)
    assert tuple(loaded.analysis_rgb[0, 0]) == (255, 255, 255)


def test_exif_gps_and_exposure_formatting(oriented_image, tmp_path):
    from PIL import ExifTags, Image
    from rea_image.image_io import read_exif

    img = Image.new("RGB", (32, 32), (10, 20, 30))
    exif = img.getexif()
    exif[ExifTags.Base.ExposureTime] = 0.8  # must not round to 1/1 s
    exif[ExifTags.Base.GPSInfo] = {1: "N"}
    path = tmp_path / "gps.jpg"
    img.save(path, format="JPEG", exif=exif)
    with Image.open(path) as reopened:
        parsed = read_exif(reopened)
    assert parsed["exposure_time"] == "0.8 s"
    assert parsed["gps_present"] is True

    loaded_no_rot = load_image(oriented_image, apply_orientation=False)
    assert loaded_no_rot.orientation_transposed is False
