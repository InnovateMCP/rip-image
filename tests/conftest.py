"""Shared fixtures: deterministic synthetic photographs for the test suite."""

from __future__ import annotations

import math
import random

import pytest
from PIL import Image, ImageDraw, ImageFilter

SEMANTIC = {
    "main_subject": "a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince",
    "subject_appearance": "matte terracotta with visible clay texture and a broad hand-thrown shoulder",
    "subject_pose": "upright on a wooden table, centred",
    "objects_relationships": "the vase sits behind the fruit, with the apple to its right and the quince to its left",
    "scene_description": "a quiet interior still life beside a window, warm plaster wall and a dark wooden table",
    "background_objects": ["window light patch", "plaster wall", "wooden table"],
    "materials_textures": "matte clay, waxy fruit skin, coarse wood grain, soft plaster",
    "photography_style": "still-life photography",
    "light_sources": ["large window at camera left"],
    "light_direction": "soft directional light from camera left and slightly above",
    "light_quality": "soft, warm, moderate contrast with gentle fill",
    "camera_angle": "slightly above table height, straight-on",
    "lens_appearance": "normal perspective with mild background falloff",
    "depth_of_field": "subject sharp, background softly defocused",
    "color_notes": "warm earth palette of terracotta, ochre and cream",
    "mood": "calm, rustic, contemplative",
    "subject_box": [0.36, 0.22, 0.33, 0.5],
}


def _make_still_life(path) -> None:
    width, height = 1200, 1600
    img = Image.new("RGB", (width, height), (208, 193, 172))
    px = img.load()
    for y in range(height):
        for x in range(width):
            base = 200 - 35 * (x / width) + 10 * math.sin(y / 190)
            px[x, y] = (int(base + 14), int(base - 2), int(base - 20))

    draw = ImageDraw.Draw(img, "RGBA")
    draw.ellipse((-180, 120, 520, 980), fill=(255, 246, 224, 95))
    draw.rectangle((0, 1130, width, height), fill=(122, 88, 58, 255))
    draw.rectangle((0, 1128, width, 1142), fill=(160, 120, 82, 255))
    draw.ellipse((470, 690, 790, 1180), fill=(176, 110, 72, 255))
    draw.rectangle((565, 610, 695, 760), fill=(176, 110, 72, 255))
    draw.ellipse((555, 588, 705, 650), fill=(150, 90, 58, 255))
    draw.ellipse((505, 760, 590, 1060), fill=(235, 190, 150, 120))
    draw.ellipse((820, 1040, 980, 1180), fill=(166, 48, 42, 255))
    draw.ellipse((850, 1000, 910, 1055), fill=(120, 30, 28, 255))
    draw.ellipse((260, 1060, 390, 1170), fill=(214, 170, 60, 255))
    for index, dx in enumerate((-45, -10, 30, 60)):
        draw.line((610 + dx, 620, 590 + dx * 2, 380 + index * 20), fill=(92, 78, 50, 255), width=7)
        draw.ellipse((575 + dx * 2, 360 + index * 20, 610 + dx * 2, 398 + index * 20), fill=(120, 96, 58, 255))

    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse((430, 1120, 900, 1240), fill=(20, 12, 8, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(26))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    random.seed(4)
    noise = Image.effect_noise((width, height), 8).convert("L")
    img = Image.composite(img, Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.04), Image.new("L", (width, height), 255))
    img.save(path, format="PNG")


@pytest.fixture(scope="session")
def sample_image(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("images") / "still_life.png"
    _make_still_life(path)
    return str(path)


@pytest.fixture(scope="session")
def oriented_image(tmp_path_factory) -> str:
    path = tmp_path_factory.mktemp("images") / "oriented.jpg"
    img = Image.new("RGB", (400, 200), (200, 100, 50))
    exif = img.getexif()
    exif[274] = 6
    img.save(path, format="JPEG", exif=exif)
    return str(path)


@pytest.fixture(scope="session")
def semantic_dict() -> dict:
    return dict(SEMANTIC)


@pytest.fixture()
def analysed(sample_image, semantic_dict):
    from rea_image.analysis.pipeline import analyse_image

    return analyse_image(sample_image, semantic=semantic_dict, use_provider=False)
