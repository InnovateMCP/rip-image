"""Measurable colour evidence: palette, saturation, contrast, temperature, grade.

The palette is computed with deterministic k-means on a downsampled copy. Named
grades are heuristic readings, never claims about a specific LUT or film stock.
"""

from __future__ import annotations

import colorsys
import math
from typing import Any

import cv2
import numpy as np

from ..models import ColorResult, Evidence, EvidenceCategory, Swatch
from .pixels import hex_color, to_gray, to_hsv, to_lab

# Descriptive anchors, used only to name a measured cluster.
ANCHORS = [
    ("black", (12, 12, 12)), ("charcoal", (38, 38, 38)), ("dark grey", (78, 78, 78)),
    ("grey", (128, 128, 128)), ("light grey", (188, 188, 188)), ("white", (246, 246, 246)),
    ("warm white", (248, 242, 230)), ("cream", (238, 224, 196)), ("beige", (214, 196, 164)),
    ("brown", (112, 76, 50)), ("tan", (186, 148, 108)), ("chocolate", (70, 45, 30)),
    ("red", (196, 38, 38)), ("crimson", (160, 20, 55)), ("rose", (214, 102, 124)),
    ("coral", (236, 120, 96)), ("orange", (232, 132, 38)), ("amber", (224, 168, 44)),
    ("gold", (206, 168, 70)), ("yellow", (232, 214, 70)), ("olive", (126, 128, 54)),
    ("lime", (148, 196, 54)), ("green", (52, 150, 68)), ("emerald", (30, 128, 96)),
    ("teal", (36, 132, 132)), ("cyan", (48, 188, 204)), ("sky blue", (108, 178, 228)),
    ("blue", (46, 92, 196)), ("navy", (28, 46, 96)), ("indigo", (78, 66, 168)),
    ("violet", (130, 88, 190)), ("purple", (104, 50, 138)), ("magenta", (196, 52, 150)),
    ("pink", (230, 144, 184)), ("peach", (240, 192, 160)), ("burgundy", (104, 26, 42)),
]


def color_name(rgb: np.ndarray | list[int]) -> str:
    r, g, b = [int(max(0, min(255, round(float(v))))) for v in rgb[:3]]
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if v < 0.10:
        return "near-black"
    if s < 0.07:
        if v > 0.92:
            return "white"
        if v > 0.68:
            return "light grey"
        if v > 0.34:
            return "grey"
        if v > 0.16:
            return "dark grey"
        return "charcoal"
    best = min(ANCHORS, key=lambda item: sum((int(item[1][i]) - int(x)) ** 2 for i, x in enumerate((r, g, b))))
    name = best[0]
    if name in ("black", "charcoal", "dark grey", "grey", "light grey", "white"):
        return name
    if s < 0.22:
        name = "muted " + name
    if v < 0.28:
        name = "dark " + name
    elif v > 0.86 and s < 0.55:
        name = "light " + name
    return name


def _merge_clusters(centers: np.ndarray, weights: np.ndarray) -> list[tuple[np.ndarray, float]]:
    order = np.argsort(weights)[::-1]
    merged: list[list[Any]] = []
    for idx in order:
        color = centers[idx].astype(np.float32)
        weight = float(weights[idx])
        placed = False
        for item in merged:
            if float(np.linalg.norm(item[0] - color)) < 19.0:
                total = item[1] + weight
                item[0] = (item[0] * item[1] + color * weight) / max(total, 1e-9)
                item[1] = total
                placed = True
                break
        if not placed:
            merged.append([color, weight])
    merged.sort(key=lambda item: item[1], reverse=True)
    total = sum(item[1] for item in merged) or 1.0
    return [(np.clip(item[0], 0, 255), item[1] / total) for item in merged]


def _palette(rgb: np.ndarray) -> tuple[list[Swatch], list[Swatch], list[Swatch], list[float]]:
    small = rgb
    h, w = rgb.shape[:2]
    scale = min(1.0, 260 / max(h, w))
    if scale < 1.0:
        small = cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
    samples = small.reshape(-1, 3).astype(np.float32)
    # A deterministic subsample avoids paying k-means on every pixel while keeping the palette stable.
    if len(samples) > 30_000:
        step = max(1, len(samples) // 30_000)
        samples = samples[::step]
    k = 7
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.2)
    try:
        _, labels, centers = cv2.kmeans(
            samples,
            k,
            None,
            criteria,
            attempts=3,
            flags=cv2.KMEANS_PP_CENTERS,
        )
        weights = np.bincount(labels.ravel(), minlength=k).astype(np.float32)
    except cv2.error:
        center = samples.mean(axis=0)
        fallback = [Swatch(hex=hex_color(center), rgb=[int(v) for v in center], name=color_name(center), share=1.0)]
        return fallback, [], [], [1.0]
    merged = _merge_clusters(centers, weights / max(1, weights.sum()))

    swatches: list[Swatch] = []
    for center, share in merged:
        if share < 0.012:
            continue
        hsv = to_hsv(np.array([[center]], dtype=np.uint8))[0, 0]
        swatches.append(
            Swatch(
                hex=hex_color(center),
                rgb=[int(round(v)) for v in center],
                name=color_name(center),
                share=round(float(share), 4),
                lightness=round(float(hsv[2] / 255), 3),
                saturation=round(float(hsv[1] / 255), 3),
            )
        )
    if not swatches:
        center = samples.mean(axis=0)
        swatches = [Swatch(hex=hex_color(center), rgb=[int(v) for v in center], name=color_name(center), share=1.0)]

    # Re-normalize after dropping tiny clusters.
    total = sum(s.share for s in swatches) or 1.0
    for swatch in swatches:
        swatch.share = round(swatch.share / total, 4)

    dominant: list[Swatch] = []
    secondary: list[Swatch] = []
    for swatch in swatches:
        if len(dominant) < 3:
            swatch.role = "dominant"
            dominant.append(swatch)
        elif len(secondary) < 3:
            swatch.role = "secondary"
            secondary.append(swatch)

    used = {s.hex for s in dominant + secondary}
    accent = sorted(
        [s for s in swatches if s.hex not in used and s.saturation >= 0.28],
        key=lambda s: (s.saturation * 0.7 + s.share * 3.0),
        reverse=True,
    )[:2]
    for swatch in accent:
        swatch.role = "accent"

    spread = float(np.std([s.share for s in swatches]))
    return dominant, secondary, accent, [s.share for s in swatches]


def _tint_label(b: float, a: float = 0.0) -> str:
    if b > 8:
        return "warm"
    if b < -6:
        return "cool"
    if b > 3 and a < -3:
        return "magenta"
    if a > 8:
        return "green"
    return "neutral"


def _estimate_cct(mean_rgb: np.ndarray) -> int | None:
    """Rough correlated colour temperature from near-neutral pixels (McCamy).

    This estimates the scene's apparent illuminant. A grade or mixed lighting can
    shift it, so callers report it as inferred with a range, never as camera EXIF.
    """
    r, g, b = [float(max(v, 1.0)) for v in mean_rgb[:3]]
    # sRGB -> XYZ (D65)
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    total = x + y + z
    if total <= 0:
        return None
    cx, cy = x / total, y / total
    denominator = 0.1858 - cy
    if abs(denominator) < 1e-6:
        return None
    n = (cx - 0.3320) / denominator
    cct = 437 * n**3 + 3601 * n**2 + 6861 * n + 5517
    if not math.isfinite(cct) or not (1500 <= cct <= 15000):
        return None
    return int(round(cct / 100) * 100)


def _temperature_words(cct: int | None, b_tint: float) -> tuple[str, str]:
    if cct is None:
        if b_tint > 10:
            return "warm", "warm cast"
        if b_tint < -8:
            return "cool", "cool cast"
        return "neutral", "neutral"
    if cct < 4200:
        return "warm", "warm cast"
    if cct > 6800:
        return "cool", "cool cast"
    return "neutral", "near-neutral"


def _grade_style(
    *, saturation: float, contrast: float, brightness: float, black: float, mean_l: float,
    shadow_b: float, highlight_b: float, warm: bool, hue_bins: int,
) -> str:
    if saturation < 0.055:
        return "black and white"
    if shadow_b < -4.5 and highlight_b > 5.5:
        return "teal-and-orange cinematic grade"
    if black > 12 and mean_l > 56 and saturation < 0.30:
        return "airy low-contrast grade with lifted blacks"
    if black > 12 and warm:
        return "vintage film-inspired grade with lifted warm blacks"
    if mean_l < 36 and saturation < 0.30:
        return "dark, desaturated cinematic grade"
    if saturation > 0.46 and contrast > 0.20:
        return "vivid high-saturation grade"
    if saturation < 0.18:
        return "muted, low-saturation grade"
    if hue_bins >= 3 and saturation > 0.36:
        return "colourful saturated grade with several distinct hues"
    if contrast > 0.26:
        return "contrasty natural grade"
    return "natural grade close to source colours"


def analyze_colors(rgb: np.ndarray) -> tuple[ColorResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    lab = to_lab(rgb).astype(np.float32)
    hsv = to_hsv(rgb).astype(np.float32)
    gray = to_gray(rgb)

    L = lab[..., 0] * (100.0 / 255.0)
    a = lab[..., 1] - 128.0
    b = lab[..., 2] - 128.0
    sat = hsv[..., 1] / 255.0
    val = hsv[..., 2] / 255.0
    lit = val > 0.12
    saturation = float(sat[lit].mean()) if lit.any() else 0.0
    contrast = float(L.std() / 100.0)
    brightness = float(L.mean() / 100.0)
    black = float(np.percentile(L, 2))
    white = float(np.percentile(L, 98))
    dynamic_range = float((white - black) / 100.0)

    neutral = np.hypot(a, b) < 14
    lo, hi = np.percentile(L, 20), np.percentile(L, 80)
    shadow_mask = (L <= lo) & (L > 3) & neutral
    highlight_mask = (L >= hi) & neutral
    shadow_a = float(a[shadow_mask].mean()) if shadow_mask.sum() > 0.005 * L.size else 0.0
    shadow_b = float(b[shadow_mask].mean()) if shadow_mask.sum() > 0.005 * L.size else 0.0
    highlight_a = float(a[highlight_mask].mean()) if highlight_mask.sum() > 0.005 * L.size else 0.0
    highlight_b = float(b[highlight_mask].mean()) if highlight_mask.sum() > 0.005 * L.size else 0.0

    neutral_pixels = rgb[(np.hypot(a, b) < 10) & (L > 22) & (L < 92)]
    if len(neutral_pixels) < 50:
        neutral_pixels = rgb[lit]
    mean_neutral = neutral_pixels.mean(axis=0) if len(neutral_pixels) else rgb.reshape(-1, 3).mean(axis=0)
    cct = _estimate_cct(mean_neutral)
    temp_word, wb_word = _temperature_words(cct, float(b.mean()))
    warm = temp_word == "warm"

    dominant, secondary, accent, _ = _palette(rgb)
    mean_rgb = [round(float(v), 1) for v in rgb.reshape(-1, 3).mean(axis=0)]
    mean_lab = [round(float(L.mean()), 1), round(float(a.mean()), 1), round(float(b.mean()), 1)]

    # Distinct vivid hue families (used only to describe a colourful grade).
    hue = hsv[..., 0] * 2.0
    vivid = (val > 0.5) & (sat > 0.45)
    hue_bins = 0
    if vivid.mean() > 0.01:
        bins = np.bincount((hue[vivid] // 30).astype(int).ravel(), minlength=12)
        hue_bins = int((bins / max(1, bins.sum()) > 0.12).sum())

    grade = _grade_style(
        saturation=saturation, contrast=contrast, brightness=brightness, black=black,
        mean_l=float(L.mean()), shadow_b=shadow_b, highlight_b=highlight_b, warm=warm, hue_bins=hue_bins,
    )
    tonal = "high-key / bright overall" if brightness > 0.66 else ("low-key / dark overall" if brightness < 0.30 else "balanced tonal range")
    shadow_tint = _tint_label(shadow_b, shadow_a)
    highlight_tint = _tint_label(highlight_b, highlight_a)

    hist, _ = np.histogram(L, bins=32, range=(0, 100))
    hist = hist / max(1, hist.sum())
    hue_hist = np.zeros(8, np.float32)
    hue_names = ["red", "orange", "yellow", "green", "cyan", "blue", "violet", "magenta"]
    if vivid.any():
        groups = ((hue[vivid] % 360) / 45).astype(int) % 8
        counts = np.bincount(groups.ravel(), minlength=8).astype(np.float32)
        hue_hist = counts / max(1, counts.sum())

    result = ColorResult(
        dominant_colors=dominant,
        secondary_colors=secondary,
        accent_colors=accent,
        color_count=len({s.hex for s in dominant + secondary + accent}),
        saturation=round(saturation, 4),
        contrast=round(contrast, 4),
        brightness=round(brightness, 4),
        dynamic_range=round(dynamic_range, 4),
        black_point=round(black, 2),
        white_point=round(white, 2),
        shadow_tint=shadow_tint,
        highlight_tint=highlight_tint,
        color_temperature=temp_word,
        temperature_kelvin_estimate=cct,
        white_balance=wb_word,
        grading_style=grade,
        tonal_style=tonal,
        mean_rgb=mean_rgb,
        mean_lab=mean_lab,
        histogram={"lightness": [round(float(v), 5) for v in hist.tolist()]},
        hue_distribution={name: round(float(v), 4) for name, v in zip(hue_names, hue_hist) if v > 0.01},
    )

    palette_text = ", ".join(f"{s.name} {s.hex} ({s.share:.0%})" for s in dominant)
    evidence = [
        Evidence(
            claim=f"Dominant palette: {palette_text}",
            value=[{"hex": s.hex, "name": s.name, "share": s.share} for s in dominant],
            category=EvidenceCategory.OBSERVED,
            confidence=0.86,
            source="k-means colour clustering",
            module="colors",
        ),
        Evidence(
            claim=f"Mean saturation {saturation:.2f}, contrast {contrast:.2f}, brightness {brightness:.2f}",
            value={"saturation": round(saturation, 3), "contrast": round(contrast, 3), "brightness": round(brightness, 3)},
            category=EvidenceCategory.OBSERVED,
            confidence=0.9,
            source="pixel_measurement",
            module="colors",
        ),
        Evidence(
            claim=f"Apparent colour temperature is {temp_word}"
            + (f" (roughly {cct} K, inferred from neutral pixels)" if cct else "")
            + f"; white balance reads as {wb_word}",
            value=cct,
            category=EvidenceCategory.INFERRED if cct else EvidenceCategory.UNCERTAIN,
            confidence=0.58 if cct else 0.35,
            source="neutral-pixel estimate",
            module="colors",
        ),
        Evidence(
            claim=f"Colour grade reads as {grade}; tonal distribution is {tonal}",
            value=grade,
            category=EvidenceCategory.INFERRED,
            confidence=0.63,
            source="heuristic from saturation, black level, tint and contrast",
            module="colors",
        ),
    ]
    if shadow_tint != "neutral" or highlight_tint != "neutral":
        evidence.append(
            Evidence(
                claim=f"Tonal tint: {shadow_tint} shadows, {highlight_tint} highlights",
                value={"shadows": shadow_tint, "highlights": highlight_tint},
                category=EvidenceCategory.INFERRED,
                confidence=0.55,
                source="Lab tint of near-neutral shadows / highlights",
                module="colors",
            )
        )

    extras = {
        "lab": lab,
        "hsv": hsv,
        "L": L,
        "hist": hist,
        "saturation": saturation,
        "brightness": brightness,
        "black": black,
        "white": white,
    }
    return result, evidence, extras
