"""Background: palette, texture, depth separation and tonal gradient."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from ..models import BackgroundResult, Evidence, EvidenceCategory, SubjectResult, Swatch
from ..util import clamp
from .colors import color_name
from .pixels import edge_energy, hex_color, to_gray, to_lab


def _background_palette(rgb: np.ndarray, mask: np.ndarray | None) -> list[Swatch]:
    h, w = rgb.shape[:2]
    if mask is None or mask.sum() < 50:
        samples = rgb.reshape(-1, 3)
    else:
        samples = rgb[mask < 0.5]
    if len(samples) < 30:
        samples = rgb.reshape(-1, 3)
    samples = samples.astype(np.float32)
    if len(samples) > 18_000:
        step = max(1, len(samples) // 18_000)
        samples = samples[::step]
    try:
        _, labels, centers = cv2.kmeans(
            samples, 4, None,
            (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 0.5),
            attempts=2, flags=cv2.KMEANS_PP_CENTERS,
        )
        weights = np.bincount(labels.ravel(), minlength=4).astype(np.float32)
        order = np.argsort(weights)[::-1]
        total = float(weights.sum()) or 1.0
        out: list[Swatch] = []
        for idx in order[:3]:
            center = centers[idx]
            out.append(
                Swatch(
                    hex=hex_color(center),
                    rgb=[int(round(v)) for v in center],
                    name=color_name(center),
                    share=round(float(weights[idx] / total), 4),
                    role="background",
                    lightness=round(float(center.max() / 255), 3),
                )
            )
        return out
    except cv2.error:
        mean = samples.mean(axis=0)
        return [Swatch(hex=hex_color(mean), rgb=[int(v) for v in mean], name=color_name(mean), share=1.0, role="background")]


def analyze_background(
    rgb: np.ndarray,
    subject: SubjectResult,
    mask: np.ndarray | None,
) -> tuple[BackgroundResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    lum = gray.astype(np.float32) / 255.0
    lab = to_lab(rgb).astype(np.float32)
    edges = edge_energy(gray)

    if mask is None or mask.shape != (h, w):
        mask_full = np.zeros((h, w), np.float32)
        if subject.primary_box:
            x, y, bw, bh = subject.primary_box
            x0, y0 = int(x * w), int(y * h)
            x1, y1 = int((x + bw) * w), int((y + bh) * h)
            mask_full[y0:y1, x0:x1] = 1.0
        mask = mask_full
    else:
        mask = (mask > 0.5).astype(np.float32)
    bg_bool = mask < 0.5
    if bg_bool.sum() < 0.02 * h * w:
        bg_bool = np.ones((h, w), bool)
        if subject.primary_box:
            x, y, bw, bh = subject.primary_box
            bg_bool[int(y * h) : int((y + bh) * h), int(x * w) : int((x + bw) * w)] = False

    palette = _background_palette(rgb, mask)
    bg_lab = lab[bg_bool]
    fg_lab = lab[mask > 0.5] if mask.any() else bg_lab
    color_separation = float(np.linalg.norm(bg_lab.mean(axis=0) - fg_lab.mean(axis=0)) / 100.0) if bg_lab.size else 0.0
    bg_sharp = float(edges[bg_bool].mean()) if bg_bool.any() else 0.0
    fg_sharp = float(edges[mask > 0.5].mean()) if mask.any() else bg_sharp
    sharp_ratio = bg_sharp / max(fg_sharp, 1e-4)

    # Background edge density, excluding strong subject borders.
    bg_edge_threshold = float(np.percentile(edges[bg_bool], 80)) if bg_bool.any() else 0.0
    edge_density = float((edges[bg_bool] > bg_edge_threshold).mean()) if bg_bool.any() else 0.0
    if edge_density < 0.12 or bg_sharp < 4.0:
        texture = "smooth, low-detail background"
    elif edge_density < 0.22 or bg_sharp < 12.0:
        texture = "lightly textured background"
    else:
        texture = "highly detailed, textured background"

    if sharp_ratio < 0.35:
        complexity = "simple background with little competing detail"
    elif sharp_ratio < 0.7:
        complexity = "moderate background detail"
    else:
        complexity = "complex background with detail throughout"

    bg_l = lum[bg_bool] if bg_bool.any() else lum.ravel()
    brightness_std = float(bg_l.std())
    if brightness_std < 0.035:
        gradient = "even, flat background tone"
    else:
        quads = {
            "top": float(lum[: h // 2][bg_bool[: h // 2]].mean()) if bg_bool[: h // 2].any() else float(np.median(bg_l)),
            "bottom": float(lum[h // 2 :][bg_bool[h // 2 :]].mean()) if bg_bool[h // 2 :].any() else float(np.median(bg_l)),
            "left": float(lum[:, : w // 2][bg_bool[:, : w // 2]].mean()) if bg_bool[:, : w // 2].any() else float(np.median(bg_l)),
            "right": float(lum[:, w // 2 :][bg_bool[:, w // 2 :]].mean()) if bg_bool[:, w // 2 :].any() else float(np.median(bg_l)),
        }
        pairs = [("vertical", quads["top"] - quads["bottom"], "lighter at the top" if quads["top"] > quads["bottom"] else "lighter at the bottom"),
                 ("horizontal", quads["left"] - quads["right"], "lighter on the left" if quads["left"] > quads["right"] else "lighter on the right")]
        axis, delta, text = max(pairs, key=lambda row: abs(row[1]))
        if abs(delta) > 0.08:
            gradient = f"soft {axis} gradient, {text}"
        else:
            gradient = "subtle uneven background tone"

    if sharp_ratio < 0.45:
        depth = "background clearly behind the subject plane and out of focus"
    elif sharp_ratio < 0.8:
        depth = "background slightly softer than the subject"
    else:
        depth = "background close to the subject in apparent depth"

    if color_separation > 0.22 or abs(float(bg_l.mean()) - float(lum[mask > 0.5].mean() if mask.any() else bg_l.mean())) > 0.18:
        separation = "strong tonal or colour separation from the subject"
    elif color_separation > 0.10:
        separation = "moderate separation from the subject"
    else:
        separation = "low separation; subject and background share similar tones"

    negative = float((np.abs(edges) <= np.percentile(edges, 35))[bg_bool].mean()) if bg_bool.any() else 0.0

    result = BackgroundResult(
        environment=None,
        dominant_colors=palette[:2],
        palette=palette,
        texture=texture,
        complexity=complexity,
        depth=depth,
        gradient=gradient,
        separation=separation,
        background_objects=[],
        negative_space=round(float(negative), 3),
        blur=round(float(clamp(1.0 - sharp_ratio)), 3),
        edge_density=round(edge_density, 3),
        background_sharpness_ratio=round(sharp_ratio, 3),
        color_separation=round(color_separation, 3),
        brightness_std=round(brightness_std, 4),
    )

    evidence = [
        Evidence(
            claim=f"Background palette: {', '.join(f'{s.name} {s.hex}' for s in palette[:3])}",
            value=[{"hex": s.hex, "name": s.name, "share": s.share} for s in palette],
            category=EvidenceCategory.OBSERVED,
            confidence=0.8,
            source="k-means over background pixels",
            module="background",
        ),
        Evidence(
            claim=f"Background texture: {texture}; {complexity}",
            value=texture,
            category=EvidenceCategory.INFERRED,
            confidence=0.62,
            source="background edge energy",
            module="background",
        ),
        Evidence(
            claim=f"Background depth: {depth} (background/subject sharpness ratio {sharp_ratio:.2f})",
            value=round(sharp_ratio, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.65,
            source="foreground/background edge energy",
            module="background",
        ),
        Evidence(
            claim=f"Subject/background separation: {separation}",
            value=round(color_separation, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.6,
            source="Lab colour distance + luminance difference",
            module="background",
        ),
        Evidence(
            claim=f"Background gradient: {gradient}",
            value=gradient,
            category=EvidenceCategory.INFERRED,
            confidence=0.55,
            source="quadrant luminance",
            module="background",
        ),
    ]
    extras = {"mask": mask, "palette": palette}
    return result, evidence, extras
