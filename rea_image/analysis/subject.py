"""Primary subject, saliency, foreground mask and face evidence.

No semantic label is invented here. The module finds *where* the visual weight
is and how strongly it separates from its surroundings; *what* the subject is
comes only from a configured vision provider or an agent's review.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from ..models import Evidence, EvidenceCategory, SubjectResult
from .pixels import edge_energy, to_gray, to_lab


def _normalize(arr: np.ndarray) -> np.ndarray:
    arr = arr.astype(np.float32)
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-9:
        return np.zeros_like(arr)
    return (arr - lo) / (hi - lo)


def spectral_saliency(gray: np.ndarray) -> np.ndarray:
    """Spectral residual saliency (Hou & Zhang) at a small fixed size."""
    small = cv2.resize(gray, (128, 128), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    fft = np.fft.fft2(small)
    amplitude = np.abs(fft)
    phase = np.angle(fft)
    log_amp = np.log(amplitude + 1e-8)
    blurred = cv2.blur(log_amp.astype(np.float32), (3, 3))
    residual = np.exp(log_amp - blurred)
    combined = np.fft.ifft2(residual * np.exp(1j * phase))
    sal = np.abs(combined) ** 2
    sal = cv2.GaussianBlur(sal.astype(np.float32), (0, 0), 3.0)
    return _normalize(sal)


def focus_saliency(gray: np.ndarray) -> np.ndarray:
    energy = edge_energy(gray)
    energy = cv2.GaussianBlur(energy, (0, 0), max(1.0, max(gray.shape) / 90))
    return _normalize(energy)


def _largest_components(mask: np.ndarray, width: int, height: int) -> list[dict[str, Any]]:
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8), iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    regions: list[dict[str, Any]] = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in stats[i])
        share = area / float(width * height)
        if share < 0.0015:
            continue
        regions.append(
            {
                "box": [x / width, y / height, w / width, h / height],
                "area_share": share,
                "component": i,
            }
        )
    regions.sort(key=lambda r: r["area_share"], reverse=True)
    return regions


def _select_box(saliency: np.ndarray, focus: np.ndarray, width: int, height: int) -> tuple[list[float] | None, list[dict[str, Any]]]:
    combined = 0.58 * saliency + 0.42 * focus
    threshold = max(float(np.percentile(combined, 90)), float(combined.mean() + combined.std() * 0.7))
    mask = (combined >= threshold).astype(np.uint8) * 255
    regions = _largest_components(mask, width, height)

    if not regions:
        # Local contrast can flatten a clean product shot; use an energy-weighted box.
        energy = focus
        threshold = max(float(np.percentile(energy, 94)), float(energy.mean() + energy.std()))
        ys, xs = np.where(energy >= threshold)
        if len(xs) < 20:
            return None, []
        x0, x1 = int(np.percentile(xs, 4)), int(np.percentile(xs, 96))
        y0, y1 = int(np.percentile(ys, 4)), int(np.percentile(ys, 96))
        if x1 <= x0 or y1 <= y0:
            return None, []
        return [x0 / width, y0 / height, (x1 - x0) / width, (y1 - y0) / height], []

    # A mask that covers almost the whole frame is usually background texture,
    # not a subject. In that case prefer the most concentrated region.
    plausible = [r for r in regions if r["area_share"] <= 0.88]
    chosen = (plausible or regions)[0]
    box = chosen["box"]
    # Expand a very tight saliency blob slightly so the mask includes the object's edges.
    if box[2] * box[3] < 0.02:
        pad = 0.02
        box = [max(0.0, box[0] - pad), max(0.0, box[1] - pad), min(1.0, box[2] + 2 * pad), min(1.0, box[3] + 2 * pad)]
    secondary = [r for r in regions if r is not chosen][:4]
    return box, secondary


def detect_faces(rgb: np.ndarray) -> list[list[float]]:
    """Haar face boxes, normalized. A face is evidence of a person, not an identity."""
    gray = to_gray(rgb)
    h, w = gray.shape[:2]
    scale = min(1.0, 720 / max(h, w))
    small = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale)))) if scale < 1.0 else gray
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    if not cascade_path.is_file():
        return []
    cascade = cv2.CascadeClassifier(str(cascade_path))
    if cascade.empty():
        return []
    faces = cascade.detectMultiScale(small, scaleFactor=1.08, minNeighbors=5, minSize=(24, 24))
    out: list[list[float]] = []
    for x, y, fw, fh in faces:
        out.append(
            [
                max(0.0, (x / scale) / w),
                max(0.0, (y / scale) / h),
                min(1.0, (fw / scale) / w),
                min(1.0, (fh / scale) / h),
            ]
        )
    return out


def foreground_mask(rgb: np.ndarray, box: list[float]) -> np.ndarray | None:
    """GrabCut foreground mask, returned at analysis resolution (0/1 float)."""
    h, w = rgb.shape[:2]
    if not box:
        return None
    x, y, bw, bh = box
    if bw * bh > 0.92 or bw < 0.02 or bh < 0.02:
        return None
    max_side = 640
    scale = min(1.0, max_side / max(h, w))
    small = cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    rect = (
        max(0, int((x - 0.03) * sw)),
        max(0, int((y - 0.03) * sh)),
        min(sw - 1, int((x + bw + 0.03) * sw)),
        min(sh - 1, int((y + bh + 0.03) * sh)),
    )
    if rect[2] - rect[0] < 8 or rect[3] - rect[1] < 8:
        return None
    mask = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    mask[rect[1] : rect[3], rect[0] : rect[2]] = cv2.GC_PR_FGD
    try:
        bgd = np.zeros((1, 65), np.float64)
        fgd = np.zeros((1, 65), np.float64)
        cv2.grabCut(small, mask, rect, bgd, fgd, 3, cv2.GC_INIT_WITH_RECT)
    except cv2.error:
        return None
    fg = np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8), iterations=2)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    share = float((fg > 0).mean())
    if share < 0.01 or share > 0.97:
        return None
    return cv2.resize(fg, (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float32) / 255.0


def _placement_from_center(cx: float, cy: float) -> str:
    horizontal = "left" if cx < 0.4 else ("right" if cx > 0.6 else "center")
    vertical = "upper" if cy < 0.4 else ("lower" if cy > 0.6 else "middle")
    if horizontal == "center" and vertical == "middle":
        return "center"
    if horizontal == "center":
        return f"{vertical} center"
    if vertical == "middle":
        return f"{horizontal} of center"
    return f"{vertical} {horizontal}"


def analyze_subject(rgb: np.ndarray, *, semantic_box: list[float] | None = None) -> tuple[SubjectResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    sal = spectral_saliency(gray)
    focus = focus_saliency(gray)
    sal_big = cv2.resize(sal, (w, h), interpolation=cv2.INTER_LINEAR)
    focus_big = cv2.resize(focus, (w, h), interpolation=cv2.INTER_LINEAR)

    faces = detect_faces(rgb)
    box, secondary = _select_box(sal_big, focus_big, w, h)
    box_source = "saliency + focus"
    if semantic_box and len(semantic_box) == 4:
        vals = [float(v) for v in semantic_box]
        if vals[2] > 0.01 and vals[3] > 0.01:
            vals[0] = max(0.0, min(0.99, vals[0]))
            vals[1] = max(0.0, min(0.99, vals[1]))
            vals[2] = min(1.0 - vals[0], vals[2])
            vals[3] = min(1.0 - vals[1], vals[3])
            box = vals
            box_source = "semantic reader"

    evidence: list[Evidence] = []
    if box is None:
        result = SubjectResult(
            face_count=len(faces),
            face_boxes=faces,
            notes="No stable salient object was found; the frame may be a texture, a flat background or an evenly weighted scene.",
        )
        evidence.append(
            Evidence(
                claim="No stable primary subject region could be isolated",
                value=None,
                category=EvidenceCategory.UNCERTAIN,
                confidence=0.6,
                source="pixel_measurement",
                module="subject",
            )
        )
        return result, evidence, {"mask": None, "saliency": sal_big, "focus": focus_big}

    mask = foreground_mask(rgb, box)
    grabcut_ok = mask is not None
    if mask is None:
        mask = np.zeros((h, w), np.float32)
        x, y, bw, bh = box
        x0, y0 = max(0, int(x * w)), max(0, int(y * h))
        x1, y1 = min(w, int((x + bw) * w)), min(h, int((y + bh) * h))
        mask[y0:y1, x0:x1] = 1.0
    mask_bool = mask > 0.5
    area_share = float(mask_bool.mean()) if mask is not None else float(box[2] * box[3])
    cx = float(box[0] + box[2] / 2)
    cy = float(box[1] + box[3] / 2)

    lab = to_lab(rgb).astype(np.float32)
    bg_bool = ~mask_bool
    if bg_bool.sum() < 0.02 * mask_bool.size:
        bg_bool = np.ones_like(mask_bool)
        bg_bool[int(box[1] * h) : int((box[1] + box[3]) * h), int(box[0] * w) : int((box[0] + box[2]) * w)] = False
    fg_lab = lab[mask_bool].mean(axis=0) if mask_bool.any() else np.array([50, 0, 0])
    bg_lab = lab[bg_bool].mean(axis=0) if bg_bool.any() else fg_lab
    color_contrast = float(np.linalg.norm(fg_lab - bg_lab) / 100.0)

    edges = edge_energy(gray)
    fg_sharp = float(edges[mask_bool].mean()) if mask_bool.any() else float(edges.mean())
    bg_sharp = float(edges[bg_bool].mean()) if bg_bool.any() else fg_sharp
    sharp_ratio = fg_sharp / max(bg_sharp, 1e-3)

    isolation = float(np.clip(0.55 * color_contrast + 0.45 * min(1.0, sharp_ratio / 2.5), 0.0, 1.0))
    secondary_out = [{**r, "box": [round(v, 4) for v in r["box"]]} for r in secondary]

    result = SubjectResult(
        primary_box=[round(float(v), 4) for v in box],
        box_pixels=[
            int(box[0] * w),
            int(box[1] * h),
            int(box[2] * w),
            int(box[3] * h),
        ],
        area_share=round(area_share, 4),
        center=[round(cx, 4), round(cy, 4)],
        placement=_placement_from_center(cx, cy),
        isolation=round(isolation, 4),
        mask_available=grabcut_ok,
        subject_sharpness_ratio=round(sharp_ratio, 3),
        color_contrast=round(color_contrast, 4),
        secondary_regions=secondary_out,
        face_count=len(faces),
        face_boxes=[[round(v, 4) for v in f] for f in faces],
        box_source=box_source,
    )

    evidence.extend(
        [
            Evidence(
                claim=f"Primary subject region: x={cx:.2f}, y={cy:.2f}, width={box[2]:.2f}, height={box[3]:.2f} (normalized)",
                value={"center": [round(cx, 4), round(cy, 4)], "box": [round(v, 4) for v in box]},
                category=EvidenceCategory.OBSERVED,
                confidence=0.82 if box_source != "semantic reader" else 0.9,
                source="saliency + focus energy" if box_source != "semantic reader" else "semantic reader + pixels",
                module="subject",
            ),
            Evidence(
                claim=f"Subject occupies approximately {area_share:.1%} of the frame",
                value=round(area_share, 4),
                category=EvidenceCategory.OBSERVED,
                confidence=0.78,
                source="segmentation",
                module="subject",
            ),
            Evidence(
                claim=f"Subject isolation score {isolation:.2f} (colour separation {color_contrast:.2f}, relative sharpness {sharp_ratio:.2f})",
                value={"isolation": round(isolation, 3), "color_contrast": round(color_contrast, 3), "sharpness_ratio": round(sharp_ratio, 3)},
                category=EvidenceCategory.INFERRED,
                confidence=0.68,
                source="pixel_measurement",
                module="subject",
            ),
        ]
    )
    if faces:
        evidence.append(
            Evidence(
                claim=f"{len(faces)} human face{'s' if len(faces) > 1 else ''} detected; this indicates a person, not an identity",
                value=len(faces),
                category=EvidenceCategory.OBSERVED,
                confidence=0.7,
                source="haar cascade",
                module="subject",
            )
        )
    if box_source == "semantic reader":
        evidence.append(
            Evidence(
                claim="Subject box was supplied by the semantic reader and refined against pixels",
                value=box,
                category=EvidenceCategory.INFERRED,
                confidence=0.85,
                source="semantic_reader",
                module="subject",
            )
        )

    return result, evidence, {"mask": mask, "saliency": sal_big, "focus": focus_big}
