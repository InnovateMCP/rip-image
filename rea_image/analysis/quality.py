"""Image quality: sharpness, noise, grain, compression, range and blur."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from ..models import CameraResult, Evidence, EvidenceCategory, QualityResult
from ..util import clamp
from .pixels import entropy, to_gray, to_lab


def _blockiness(gray: np.ndarray) -> float:
    """Ratio of 8-pixel block-boundary differences to ordinary differences."""
    h, w = gray.shape[:2]
    dx = np.abs(np.diff(gray.astype(np.float32), axis=1))
    dy = np.abs(np.diff(gray.astype(np.float32), axis=0))
    if dx.size == 0 or dy.size == 0:
        return 1.0
    cols = np.arange(7, dx.shape[1], 8)
    rows = np.arange(7, dy.shape[0], 8)
    boundary = float(np.concatenate([dx[:, cols].ravel(), dy[rows, :].ravel()]).mean()) if len(cols) or len(rows) else 0.0
    overall = float(np.concatenate([dx.ravel(), dy.ravel()]).mean()) + 1e-6
    return boundary / overall


def _motion_blur(gray: np.ndarray) -> tuple[str, float]:
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    jxx = float((gx * gx).mean())
    jyy = float((gy * gy).mean())
    jxy = float((gx * gy).mean())
    trace = jxx + jyy
    if trace <= 1e-6:
        return "not detected", 0.0
    disc = np.sqrt(max(0.0, (jxx - jyy) ** 2 + 4 * jxy**2))
    coherence = float(disc / trace)
    if coherence > 0.62:
        return "possible directional blur (uncertain; hard edges also create coherence)", coherence
    return "no significant directional motion blur detected", coherence


def analyze_quality(rgb: np.ndarray, camera: CameraResult | None = None) -> tuple[QualityResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    scale = min(1.0, 1400 / max(h, w))
    sample = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA) if scale < 1.0 else gray

    lap = cv2.Laplacian(sample, cv2.CV_32F)
    lap_var = float(lap.var())
    gx = cv2.Sobel(sample, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(sample, cv2.CV_32F, 0, 1, ksize=3)
    tenengrad = float((gx * gx + gy * gy).mean())
    sharpness_score = float(clamp(np.log10(lap_var + 1.0) / 3.2))
    if sharpness_score < 0.28:
        sharpness = "soft or out of focus"
    elif sharpness_score < 0.50:
        sharpness = "acceptable but not crisp"
    elif sharpness_score < 0.76:
        sharpness = "sharp"
    else:
        sharpness = "very sharp with fine detail"

    edge_mag = np.hypot(gx, gy)
    edge_clarity = float(np.percentile(edge_mag, 92) / 255.0)
    texture_detail = float(clamp(0.55 * entropy(sample) + 0.45 * float((edge_mag > np.percentile(edge_mag, 82)).mean()) * 8.0))

    # Noise in flat areas: robust residual after a median filter.
    median = cv2.medianBlur(sample, 3)
    residual = sample.astype(np.float32) - median.astype(np.float32)
    flat = edge_mag < np.percentile(edge_mag, 45)
    if flat.sum() > 50:
        sigma = float(1.4826 * np.median(np.abs(residual[flat] - np.median(residual[flat]))))
    else:
        sigma = float(1.4826 * np.median(np.abs(residual - np.median(residual))))
    noise_level = float(clamp(sigma / 8.0))
    if noise_level < 0.10:
        noise = "very low noise"
    elif noise_level < 0.22:
        noise = "low noise"
    elif noise_level < 0.42:
        noise = "visible image noise"
    else:
        noise = "high image noise"

    block = _blockiness(sample)
    if block > 1.20:
        compression = "visible JPEG block artifacts"
    elif block > 1.07:
        compression = "mild compression artifacts"
    else:
        compression = "no significant compression artifacts"

    lab = to_lab(rgb).astype(np.float32)
    L = lab[..., 0] * 100 / 255
    dynamic_range = float((np.percentile(L, 98) - np.percentile(L, 2)) / 100.0)
    clipped = float(((L > 98.5) | (L < 1.5)).mean())

    motion, coherence = _motion_blur(sample)
    depth_blur = camera.depth_of_field if camera else "not assessed"
    mp = w * h / 1_000_000
    resolution = (
        "low resolution" if mp < 0.5 else
        "moderate resolution" if mp < 2.0 else
        "high resolution" if mp < 12.0 else "very high resolution"
    )

    score = 0.45 * sharpness_score + 0.2 * (1 - noise_level) + 0.2 * (1 - clamp((block - 1) / 0.5)) + 0.15 * clamp(dynamic_range / 0.8)
    if score >= 0.75:
        overall = "high visual quality"
    elif score >= 0.55:
        overall = "good visual quality"
    elif score >= 0.35:
        overall = "usable quality with visible limitations"
    else:
        overall = "low visual quality (soft, noisy or heavily compressed)"

    result = QualityResult(
        sharpness_score=round(sharpness_score, 3),
        sharpness=sharpness,
        edge_clarity=round(edge_clarity, 3),
        texture_detail=round(texture_detail, 3),
        noise_level=round(noise_level, 3),
        noise=noise,
        grain="visible grain-like texture (source not identifiable)" if 0.22 <= noise_level <= 0.46 else "clean, smooth tonal areas",
        compression_artifacts=compression,
        blockiness=round(block, 3),
        dynamic_range=round(dynamic_range, 3),
        motion_blur=motion,
        depth_blur=depth_blur,
        resolution_class=resolution,
        material_realism="not assessed without semantic vision",
        overall=overall,
        lap_var=round(lap_var, 2),
        tenengrad=round(tenengrad, 2),
        clipped_pct=round(clipped * 100, 2),
        motion_coherence=round(coherence, 3),
        quality_score=round(float(score), 3),
    )

    evidence = [
        Evidence(
            claim=f"Sharpness: {sharpness} (Laplacian variance {lap_var:.0f}, quality score {sharpness_score:.2f})",
            value=round(lap_var, 1),
            category=EvidenceCategory.OBSERVED,
            confidence=0.78,
            source="Laplacian variance / Tenengrad",
            module="quality",
        ),
        Evidence(
            claim=f"Noise: {noise} (robust sigma {sigma:.2f}); {result.grain}",
            value=round(noise_level, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.58,
            source="flat-region residual estimate",
            module="quality",
        ),
        Evidence(
            claim=f"Compression: {compression} (blockiness ratio {block:.2f})",
            value=round(block, 3),
            category=EvidenceCategory.OBSERVED,
            confidence=0.65,
            source="8-pixel block-boundary analysis",
            module="quality",
        ),
        Evidence(
            claim=f"Dynamic range: {dynamic_range:.2f} (L* 2nd-98th percentile); {clipped:.2%} of pixels clipped",
            value=round(dynamic_range, 3),
            category=EvidenceCategory.OBSERVED,
            confidence=0.85,
            source="L* percentiles",
            module="quality",
        ),
        Evidence(
            claim=f"Motion blur: {motion} (structure-tensor coherence {coherence:.2f})",
            value=round(coherence, 3),
            category=EvidenceCategory.INFERRED if coherence <= 0.62 else EvidenceCategory.UNCERTAIN,
            confidence=0.4,
            source="structure tensor",
            module="quality",
        ),
        Evidence(
            claim=f"Overall quality: {overall}",
            value=round(float(score), 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.62,
            source="combined sharpness / noise / compression / range score",
            module="quality",
        ),
    ]
    if camera:
        evidence.append(
            Evidence(
                claim=f"Depth-related blur: {camera.depth_of_field}; focus plane {camera.focus_plane}",
                value=camera.depth_of_field,
                category=EvidenceCategory.INFERRED,
                confidence=0.6,
                source="focus map",
                module="quality",
            )
        )
    else:
        evidence.append(
            Evidence(
                claim="Material realism and whether the image is synthetic cannot be established from forensic pixels alone",
                value=None,
                category=EvidenceCategory.UNCERTAIN,
                confidence=0.7,
                source="limitation",
                module="quality",
            )
        )

    extras = {"L": L, "lap_var": lap_var}
    return result, evidence, extras
