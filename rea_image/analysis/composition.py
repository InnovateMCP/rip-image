"""Composition: placement, scale, thirds, symmetry, balance and line geometry."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from ..models import CompositionResult, Evidence, EvidenceCategory, SubjectResult
from ..util import clamp
from .pixels import edge_energy, to_gray


def _line_geometry(gray: np.ndarray) -> dict[str, Any]:
    h, w = gray.shape[:2]
    scale = min(1.0, 900 / max(h, w))
    small = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale)))) if scale < 1.0 else gray
    edges = cv2.Canny(small, 50, 140)
    min_len = int(min(small.shape) * 0.16)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=50, minLineLength=min_len, maxLineGap=18)
    horizontal: list[tuple[float, float, float]] = []  # (angle, y_norm, weight)
    vertical: list[float] = []
    diagonal: list[float] = []
    angles: list[float] = []
    if lines is not None:
        for raw in lines[:, 0, :]:
            x1, y1, x2, y2 = [float(v) for v in raw]
            dx, dy = x2 - x1, y2 - y1
            length = float(np.hypot(dx, dy))
            if length < min_len:
                continue
            angle = float(np.rad2deg(np.arctan2(dy, dx)))
            norm_angle = ((angle + 90) % 180) - 90  # -90..90
            angles.append(norm_angle)
            weight = length / max(small.shape)
            if abs(norm_angle) <= 15:
                horizontal.append((norm_angle, ((y1 + y2) / 2) / small.shape[0], weight))
            elif abs(norm_angle) >= 72:
                vertical.append(norm_angle)
            else:
                diagonal.append(norm_angle)

    horizon = None
    horizon_y = None
    if horizontal:
        total = sum(row[2] for row in horizontal) or 1.0
        y_norm = sum(row[1] * row[2] for row in horizontal) / total
        horizon_y = round(float(y_norm), 4)
        if y_norm < 0.30:
            horizon = f"high in the frame (about {y_norm:.0%} from the top), suggesting a downward camera tilt"
        elif y_norm > 0.70:
            horizon = f"low in the frame (about {y_norm:.0%} from the top), suggesting an upward camera tilt"
        else:
            horizon = f"near the middle of the frame (about {y_norm:.0%} from the top)"
    if horizontal:
        roll = float(np.median([row[0] for row in horizontal]))
    elif vertical:
        # norm_angle for near-vertical lines sits in [-90, -72] or [72, 90];
        # fold both halves into signed deviation from 90 degrees (-18..18).
        roll = float(np.median([(a - 90.0 if a > 0 else a + 90.0) for a in vertical]))
    else:
        roll = 0.0
    return {
        "horizontal_count": len(horizontal),
        "vertical_count": len(vertical),
        "diagonal_count": len(diagonal),
        "horizon": horizon,
        "horizon_y": horizon_y,
        "roll": round(roll, 2),
        "leading_lines": len(diagonal) >= 2,
        "line_count": len(angles),
        "line_angle": round(float(np.median(angles)), 2) if angles else None,
    }


def _symmetry(gray: np.ndarray) -> tuple[float, float, float]:
    small = cv2.resize(gray, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32)
    edges = edge_energy(small.astype(np.uint8))
    edges = edges / (edges.max() + 1e-9)
    flip_lr = np.fliplr(small)
    flip_edges = np.fliplr(edges)
    luma = 1.0 - float(np.abs(small - flip_lr).mean() / 255.0)
    structure = 1.0 - float(np.abs(edges - flip_edges).mean())
    combined = 0.4 * luma + 0.6 * structure
    top = small[:128]
    bottom_flip = np.flipud(small[128:])
    vertical_luma = 1.0 - float(np.abs(top - bottom_flip).mean() / 255.0)
    return float(clamp(combined)), float(clamp(luma)), float(clamp(vertical_luma))


def _balance(saliency: np.ndarray, width: int, height: int) -> tuple[list[float], float, float, float, float]:
    total = float(saliency.sum())
    if total <= 1e-9:
        return [0.5, 0.5], 0.5, 0.5, 0.5, 0.0
    ys, xs = np.indices(saliency.shape)
    cx = float((xs * saliency).sum() / total / max(1, width - 1))
    cy = float((ys * saliency).sum() / total / max(1, height - 1))
    left = float(saliency[:, : width // 2].sum() / total)
    top = float(saliency[: height // 2, :].sum() / total)
    distance = float(np.hypot(cx - 0.5, cy - 0.5) / 0.7071)
    score = float(clamp(1.0 - distance))
    return [round(cx, 4), round(cy, 4)], round(left, 4), round(top, 4), score, distance


def analyze_composition(
    rgb: np.ndarray,
    subject: SubjectResult,
    subject_mask: np.ndarray | None,
    saliency: np.ndarray | None,
    *,
    face_count: int = 0,
) -> tuple[CompositionResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    lines = _line_geometry(gray)
    sym_score, luma_sym, vertical_sym = _symmetry(gray)
    if sym_score >= 0.84:
        symmetry = "strong bilateral symmetry"
    elif sym_score >= 0.72:
        symmetry = "near-symmetrical with deliberate imbalance"
    else:
        symmetry = "asymmetric"

    if saliency is None:
        saliency = edge_energy(gray).astype(np.float32)
    if saliency.shape != (h, w):
        saliency = cv2.resize(saliency, (w, h), interpolation=cv2.INTER_LINEAR)
    sal_float = saliency.astype(np.float32)
    if sal_float.max() > 1.5:
        sal_float = sal_float / (sal_float.max() + 1e-9)
    mass_center, left_share, top_share, balance_score, distance = _balance(sal_float, w, h)

    box = subject.primary_box
    if box:
        cx, cy = subject.center or [box[0] + box[2] / 2, box[1] + box[3] / 2]
        intersections = [(1 / 3, 1 / 3), (2 / 3, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 2 / 3)]
        thirds_distance = min(float(np.hypot(cx - ix, cy - iy)) for ix, iy in intersections)
        center_distance = float(np.hypot(cx - 0.5, cy - 0.5))
        if thirds_distance <= 0.055:
            thirds = "subject on a rule-of-thirds intersection"
        elif thirds_distance <= 0.11:
            thirds = "subject near a rule-of-thirds intersection"
        elif center_distance <= 0.06:
            thirds = "centred composition rather than rule of thirds"
        else:
            thirds = "subject does not align with rule-of-thirds intersections"
        if box[0] <= 0.015 or box[1] <= 0.015 or box[0] + box[2] >= 0.985 or box[1] + box[3] >= 0.985:
            crop = "subject is cropped by at least one frame edge"
        else:
            crop = "subject is fully contained within the frame"
        margin = min(box[0], box[1], 1 - box[0] - box[2], 1 - box[1] - box[3])
    else:
        cx, cy = 0.5, 0.5
        thirds_distance = None
        thirds = "no stable subject region to test against the thirds grid"
        crop = "no stable subject crop detected"
        margin = 0.5

    area = subject.area_share
    if area >= 0.42:
        scale_word = "dominant, filling much of the frame"
        framing = "tight, close framing"
    elif area >= 0.20:
        scale_word = "large within the frame"
        framing = "medium-close framing"
    elif area >= 0.075:
        scale_word = "medium within the frame"
        framing = "moderate framing with visible surroundings"
    elif area >= 0.025:
        scale_word = "small within the frame"
        framing = "wide environmental framing"
    else:
        scale_word = "very small within the frame"
        framing = "very wide framing; the subject is a detail in the scene"

    mask = subject_mask
    if mask is None:
        mask = np.zeros((h, w), np.float32)
        if box:
            x0, y0 = int(box[0] * w), int(box[1] * h)
            x1, y1 = int((box[0] + box[2]) * w), int((box[1] + box[3]) * h)
            mask[y0:y1, x0:x1] = 1.0
    else:
        mask = (mask > 0.5).astype(np.float32)
    bg = mask < 0.5
    edges = edge_energy(gray)
    if bg.any():
        threshold = float(np.percentile(edges, 35))
        negative = float(((edges <= threshold) & bg).sum() / max(1, bg.sum()))
        bg_edge = float((edges > np.percentile(edges, 75))[bg].mean())
    else:
        negative = 0.0
        bg_edge = 0.0
    if bg_edge < 0.06:
        complexity = "clean, low-complexity background"
    elif bg_edge < 0.14:
        complexity = "moderately detailed background"
    else:
        complexity = "busy, highly detailed background"

    if subject.subject_sharpness_ratio >= 2.2:
        depth_layers = "clearly separated subject and background (foreground plane reads sharper)"
    elif subject.subject_sharpness_ratio >= 1.35:
        depth_layers = "subject and background partly separated"
    else:
        depth_layers = "compressed depth; subject and background share a similar plane"

    if left_share > 0.58:
        balance = "visually heavier on the left, offset by quieter space on the right"
    elif left_share < 0.42:
        balance = "visually heavier on the right, offset by quieter space on the left"
    elif top_share > 0.58:
        balance = "visually heavier in the upper half"
    elif top_share < 0.42:
        balance = "visually heavier in the lower half"
    else:
        balance = "broadly balanced around the centre"

    result = CompositionResult(
        subject_box=subject.primary_box,
        subject_center=subject.center,
        subject_placement=subject.placement,
        subject_scale=f"{scale_word} ({area:.1%} of frame area)",
        rule_of_thirds=thirds,
        thirds_distance=round(thirds_distance, 4) if thirds_distance is not None else None,
        symmetry=symmetry,
        symmetry_score=round(sym_score, 3),
        negative_space=round(float(negative), 3),
        balance=balance,
        balance_left_right=left_share,
        balance_top_bottom=top_share,
        visual_mass=mass_center,
        framing=framing,
        crop=crop,
        horizon=lines["horizon"],
        leading_lines=lines["leading_lines"],
        line_angle=lines["line_angle"],
        vanishing_point_hint="strong converging lines present" if lines["vertical_count"] >= 4 else None,
        depth_layers=depth_layers,
        background_complexity=complexity,
        edge_density=round(float((edges > np.percentile(edges, 85)).mean()), 4),
        visual_balance_score=round(balance_score, 3),
        symmetry_luma=round(luma_sym, 3),
        symmetry_vertical=round(vertical_sym, 3),
        line_count=lines["line_count"],
        subject_margin=round(float(margin), 4),
        face_count=face_count,
    )

    evidence = [
        Evidence(
            claim=f"Subject placement: {subject.placement}; {thirds}",
            value={"center": subject.center, "placement": subject.placement},
            category=EvidenceCategory.OBSERVED,
            confidence=0.8,
            source="saliency centroid + subject mask",
            module="composition",
        ),
        Evidence(
            claim=f"Subject scale: {scale_word}; {framing}; {crop}",
            value=round(area, 4),
            category=EvidenceCategory.OBSERVED,
            confidence=0.82,
            source="subject mask area",
            module="composition",
        ),
        Evidence(
            claim=f"Bilateral symmetry score {sym_score:.2f} ({symmetry})",
            value=round(sym_score, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.6,
            source="mirror comparison of luminance and edges",
            module="composition",
        ),
        Evidence(
            claim=f"Negative space around the subject: {negative:.0%}; {complexity}",
            value=round(negative, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.62,
            source="background edge density",
            module="composition",
        ),
        Evidence(
            claim=f"{balance}; visual balance score {balance_score:.2f}",
            value={"left_share": left_share, "top_share": top_share, "balance": balance_score},
            category=EvidenceCategory.INFERRED,
            confidence=0.55,
            source="saliency mass distribution",
            module="composition",
        ),
    ]
    if lines["horizon"]:
        evidence.append(
            Evidence(
                claim=f"Horizon / dominant horizontal line: {lines['horizon']}",
                value=lines["horizon"],
                category=EvidenceCategory.INFERRED,
                confidence=0.45,
                source="Hough line geometry",
                module="composition",
            )
        )
    if lines["leading_lines"]:
        evidence.append(
            Evidence(
                claim=f"Leading lines detected: {lines['diagonal_count']} strong diagonal segments",
                value=lines["diagonal_count"],
                category=EvidenceCategory.OBSERVED,
                confidence=0.55,
                source="Hough line geometry",
                module="composition",
            )
        )
    extras = {"lines": lines, "symmetry_luma": luma_sym, "symmetry_vertical": vertical_sym}
    return result, evidence, extras
