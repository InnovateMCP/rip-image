"""Lighting: direction, contrast, softness, fill, rim, exposure and shadows."""

from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np

from ..models import ColorResult, Evidence, EvidenceCategory, LightingResult, SubjectResult
from .pixels import linear_luminance, quadrant_means, to_gray, to_lab


def _region_luma(lum: np.ndarray, mask: np.ndarray | None) -> np.ndarray:
    if mask is not None and mask.any():
        values = lum[mask > 0.5]
        if values.size >= 20:
            return values
    h, w = lum.shape[:2]
    return lum[int(h * 0.2) : int(h * 0.8), int(w * 0.2) : int(w * 0.8)].ravel()


def _quadrant_means_masked(lum: np.ndarray, mask: np.ndarray) -> dict[str, float]:
    h, w = lum.shape[:2]
    m = mask > 0.5
    slices = {
        "top_left": (slice(0, h // 2), slice(0, w // 2)),
        "top_right": (slice(0, h // 2), slice(w // 2, w)),
        "bottom_left": (slice(h // 2, h), slice(0, w // 2)),
        "bottom_right": (slice(h // 2, h), slice(w // 2, w)),
    }
    quads: dict[str, float] = {}
    for key, (ys, xs) in slices.items():
        sub_m = m[ys, xs]
        if sub_m.any():
            quads[key] = float(lum[ys, xs][sub_m].mean())
    return quads


def _brightest_quadrant(lum: np.ndarray, mask: np.ndarray | None) -> tuple[str, float, float]:
    if mask is not None and mask.any():
        quads = _quadrant_means_masked(lum, mask)
        # If the subject lies entirely within one image quadrant, split its own
        # bounding box into quadrants so we still measure which side is lit.
        if len(quads) == 1:
            ys, xs = np.where(mask > 0.5)
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            if y1 - y0 >= 4 and x1 - x0 >= 4:
                sub_quads = _quadrant_means_masked(lum[y0:y1, x0:x1], mask[y0:y1, x0:x1])
                if sub_quads:
                    quads = sub_quads
        if not quads:
            quads = quadrant_means(lum)
    else:
        quads = quadrant_means(lum)
    name = max(quads, key=quads.get)
    centers = {
        "top_left": (0.25, 0.25), "top_right": (0.75, 0.25),
        "bottom_left": (0.25, 0.75), "bottom_right": (0.75, 0.75),
    }
    cx, cy = centers[name]
    angle = float(np.rad2deg(np.arctan2(cy - 0.5, cx - 0.5)))
    return name, angle, float(quads[name])


def _ratio(lum: np.ndarray, mask: np.ndarray | None) -> tuple[float, float, float]:
    values = _region_luma(lum, mask)
    if values.size < 20:
        return 1.0, 0.0, 0.0
    lit = float(np.percentile(values, 88))
    shadow = float(np.percentile(values, 12))
    ratio = (lit + 1e-5) / (shadow + 1e-5)
    return float(ratio), lit, shadow


def _softness(lum: np.ndarray, mask: np.ndarray | None, ratio: float) -> tuple[str, float]:
    values = _region_luma(lum, mask)
    if values.size < 20:
        return "not determinable", 0.5
    p5, p25, p75, p95 = [float(np.percentile(values, p)) for p in (5, 25, 75, 95)]
    spread = (p75 - p25) / max(p95 - p5, 1e-6)
    if ratio < 1.32:
        return "soft or flat light; no strong lit-to-shadow edge", spread
    if ratio >= 2.4 and spread <= 0.34:
        return "hard light with a clear lit-to-shadow edge", spread
    if ratio >= 1.8 and spread <= 0.48:
        return "moderately hard directional light", spread
    return "soft directional light with a broad transition", spread


def _rim(lum: np.ndarray, mask: np.ndarray | None) -> tuple[str, float]:
    if mask is None or not mask.any():
        return "not detected", 0.0
    m = (mask > 0.5).astype(np.uint8)
    kernel = np.ones((7, 7), np.uint8)
    outer = (cv2.dilate(m, kernel) - cv2.erode(m, kernel)).astype(bool)
    inner = cv2.erode(m, kernel).astype(bool)
    if outer.sum() < 30 or inner.sum() < 30:
        return "not detected", 0.0
    ring = float(lum[outer].mean())
    body = float(lum[inner].mean())
    score = ring / max(body, 1e-5)
    if score >= 1.28:
        return "bright edge / rim light visible around the subject", float(score)
    if score <= 0.78:
        return "subject edges fall into shadow; no rim light", float(score)
    return "no distinct rim light", float(score)


def _specular(lum: np.ndarray, mask: np.ndarray | None) -> tuple[int, float]:
    hot = ((lum > 0.88) & ((mask > 0.5) if mask is not None else True)).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(hot, connectivity=8)
    if n <= 1:
        return 0, 0.0
    area = sum(int(stats[i, cv2.CC_STAT_AREA]) for i in range(1, n))
    total = int(mask.sum()) if mask is not None and mask.any() else lum.size
    return n - 1, area / max(1, total)


def analyze_lighting(
    rgb: np.ndarray,
    subject: SubjectResult,
    mask: np.ndarray | None,
    *,
    colors: ColorResult | None = None,
) -> tuple[LightingResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    lum = linear_luminance(rgb)
    gray = to_gray(rgb)
    lab = to_lab(rgb).astype(np.float32)
    L = lab[..., 0] * 100.0 / 255.0

    if mask is not None and mask.shape != (h, w):
        mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
    mask_bool = (mask > 0.5) if mask is not None else None

    quad, angle, _ = _brightest_quadrant(lum, mask)
    direction = {
        "top_left": "upper left", "top_right": "upper right",
        "bottom_left": "lower left", "bottom_right": "lower right",
    }[quad]
    ratio, lit_luma, shadow_luma = _ratio(lum, mask)
    stops = math.log2(max(ratio, 1.0001))
    softness, spread = _softness(lum, mask, ratio)

    subject_median = float(np.median(_region_luma(lum, mask)))
    bg_values = lum[mask_bool == False] if mask_bool is not None else None  # noqa: E712
    bg_median = float(np.median(bg_values)) if bg_values is not None and bg_values.size > 50 else float(np.median(lum))
    backlit = bg_median > subject_median * 1.35 and bg_median - subject_median > 0.07
    if backlit:
        key_direction = "from behind the subject (backlit; background brighter than subject)"
        pattern = "backlit / rim-lit composition"
    elif ratio < 1.28:
        key_direction = "frontal or very diffuse light; no dominant side"
        pattern = "flat frontal light"
    else:
        key_direction = f"from the {direction}"
        vertical = "upper" if quad.startswith("top") else "lower"
        side = "left" if quad.endswith("left") else "right"
        if abs(angle) < 55 or abs(angle) > 125:
            pattern = f"directional side light from the {side}"
        elif vertical == "upper":
            pattern = f"directional light from above and the {side}"
        else:
            pattern = f"low directional light from below and the {side}"

    if ratio < 1.35:
        fill = "very high fill; shadow side almost as bright as the lit side"
    elif ratio < 2.0:
        fill = "strong fill; open shadows"
    elif ratio < 3.2:
        fill = "moderate fill; shadows retain detail"
    else:
        fill = "minimal fill; deep shadows with strong separation"

    rim_text, rim_score = _rim(lum, mask)
    spec_count, spec_share = _specular(lum, mask)
    clipped_high = float((L > 98.5).mean() * 100)
    clipped_low = float((L < 1.5).mean() * 100)

    if clipped_high > 2.0:
        highlights = "clipped specular highlights present"
    elif clipped_high > 0.2:
        highlights = "small clipped highlights"
    else:
        highlights = "highlights retain detail without significant clipping"

    if spec_share > 0.012 and spec_count >= 2:
        reflections = "specular reflections visible on glossy surfaces"
    elif spec_count > 0:
        reflections = "a few small specular highlights"
    else:
        reflections = "no clear specular reflections detected"

    shadow_direction = (
        "shadows fall toward the lower right" if quad == "top_left"
        else "shadows fall toward the lower left" if quad == "top_right"
        else "shadows fall toward the upper right" if quad == "bottom_left"
        else "shadows fall toward the upper left" if quad == "bottom_right"
        else "shadow direction is not determinable"
    )
    shadow_share = float((L < 22).mean())
    if backlit:
        shadow_softness = "subject-side shadows; edge detail is hard to separate from the bright background"
        shadow_length = "not measurable against a bright background"
    elif ratio >= 3.0 and spread <= 0.4:
        shadow_softness = "defined shadow edges"
        shadow_length = "moderate shadow length close to the subject" if shadow_share < 0.35 else "long shadows extending across the frame"
    elif ratio >= 1.8:
        shadow_softness = "soft-edged shadows"
        shadow_length = "short to moderate shadows"
    else:
        shadow_softness = "shadows are broad and diffuse"
        shadow_length = "shadows blend into the ambient light"

    if clipped_high > 3.0:
        exposure = "bright exposure with highlight clipping"
    elif clipped_low > 3.0:
        exposure = "dark exposure with crushed shadows"
    elif L.mean() > 68:
        exposure = "bright, high-key exposure"
    elif L.mean() < 30:
        exposure = "dark, low-key exposure"
    else:
        exposure = "balanced midtone exposure"

    temp = colors.color_temperature if colors else "neutral"
    cct = colors.temperature_kelvin_estimate if colors else None
    point_lights = 0
    hot = (gray > 242).astype(np.uint8)
    n, _, stats, _ = cv2.connectedComponentsWithStats(hot, connectivity=8)
    for i in range(1, n):
        area = int(stats[i, cv2.CC_STAT_AREA])
        if 2 <= area <= 0.003 * h * w:
            point_lights += 1

    if point_lights >= 3:
        natural = "artificial lighting with several visible point sources"
        light_sources = [f"{point_lights} small bright point sources"]
    elif temp == "warm" and spec_share > 0.006:
        natural = "likely artificial warm light (inferred)"
        light_sources = ["unidentified warm source"]
    elif temp == "cool" and cct and 5000 <= cct <= 7000 and not backlit:
        natural = "consistent with daylight (inferred)"
        light_sources = ["broad daylight-like source"]
    elif ratio < 1.4:
        natural = "diffuse ambient light; source type cannot be confirmed"
        light_sources = ["unidentified diffuse source"]
    else:
        natural = "single dominant source; natural or artificial cannot be confirmed from pixels alone"
        light_sources = ["one dominant unidentified source"]

    result = LightingResult(
        key_light_direction=key_direction,
        key_light_angle_degrees=round(angle, 1),
        light_quality=softness,
        contrast_ratio=f"{ratio:.2f}:1",
        contrast_stops=round(stops, 2),
        fill=fill,
        rim_light=rim_text,
        ambient_light="high ambient floor" if ratio < 1.5 else ("moderate ambient fill" if ratio < 3 else "low ambient fill; deep shadows"),
        shadow_direction=shadow_direction,
        shadow_softness=shadow_softness,
        shadow_length=shadow_length,
        highlights=highlights,
        clipped_highlights_pct=round(clipped_high, 2),
        clipped_shadows_pct=round(clipped_low, 2),
        exposure=exposure,
        color_temperature=temp,
        temperature_kelvin_estimate=cct,
        natural_or_artificial=natural,
        reflections=reflections,
        light_sources=light_sources,
        lighting_pattern=pattern,
        rim_score=round(rim_score, 3),
        specular_count=spec_count,
        shadow_share=round(shadow_share, 3),
        softness_spread=round(spread, 3),
        backlit=backlit,
        brightest_quadrant=quad,
    )

    evidence = [
        Evidence(
            claim=f"Key light direction: {key_direction} (brightest subject quadrant: {quad})",
            value=quad,
            category=EvidenceCategory.INFERRED,
            confidence=0.62 if not backlit else 0.55,
            source="subject luminance quadrants + background separation",
            module="lighting",
        ),
        Evidence(
            claim=f"Lit-to-shadow contrast is approximately {ratio:.1f}:1 ({stops:.1f} stops)",
            value=round(ratio, 3),
            category=EvidenceCategory.OBSERVED,
            confidence=0.7,
            source="linear luminance percentiles within the subject region",
            module="lighting",
        ),
        Evidence(
            claim=f"Light quality reads as {softness}",
            value=softness,
            category=EvidenceCategory.INFERRED,
            confidence=0.58,
            source="contrast ratio + tonal transition spread",
            module="lighting",
        ),
        Evidence(
            claim=f"Fill light: {fill}; ambient level: {result.ambient_light}",
            value=fill,
            category=EvidenceCategory.INFERRED,
            confidence=0.6,
            source="shadow-side luminance",
            module="lighting",
        ),
        Evidence(
            claim=f"{rim_text} (edge/body luminance ratio {rim_score:.2f})",
            value=round(rim_score, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.5,
            source="subject border vs interior luminance",
            module="lighting",
        ),
        Evidence(
            claim=f"Exposure: {exposure}; clipped highlights {clipped_high:.2f}%, clipped shadows {clipped_low:.2f}%",
            value={"highlights_pct": round(clipped_high, 2), "shadows_pct": round(clipped_low, 2)},
            category=EvidenceCategory.OBSERVED,
            confidence=0.9,
            source="L* percentile clipping",
            module="lighting",
        ),
        Evidence(
            claim=f"Light source type: {natural}",
            value=natural,
            category=EvidenceCategory.INFERRED if "consistent" in natural or "likely" in natural else EvidenceCategory.UNCERTAIN,
            confidence=0.42 if "cannot" in natural else 0.5,
            source="point lights + colour temperature + contrast",
            module="lighting",
        ),
    ]
    if backlit:
        evidence.append(
            Evidence(
                claim=f"Background median luminance is {bg_median:.3f} vs subject {subject_median:.3f}, supporting a backlit reading",
                value=round(bg_median - subject_median, 4),
                category=EvidenceCategory.INFERRED,
                confidence=0.66,
                source="foreground/background luminance",
                module="lighting",
            )
        )

    extras = {"luminance": lum, "L": L, "shadow_share": shadow_share, "mask": mask_bool}
    return result, evidence, extras
