"""Camera and perspective: apparent angle, lens character, focus plane, DoF.

Exact focal length and camera position cannot be recovered from one uncalibrated
frame. The module reports apparent classes and always states that limitation.
"""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

from ..models import CameraResult, CompositionResult, Evidence, EvidenceCategory, ExifInfo, SubjectResult
from ..util import clamp
from .pixels import edge_energy, to_gray


def focus_map(gray: np.ndarray, rows: int = 10, cols: int = 10) -> np.ndarray:
    h, w = gray.shape[:2]
    out = np.zeros((rows, cols), np.float32)
    for r in range(rows):
        for c in range(cols):
            cell = gray[r * h // rows : (r + 1) * h // rows, c * w // cols : (c + 1) * w // cols]
            if cell.size < 16:
                continue
            lap = cv2.Laplacian(cell, cv2.CV_32F)
            out[r, c] = float(lap.var())
    return out


def _perspective(gray: np.ndarray) -> dict[str, Any]:
    h, w = gray.shape[:2]
    scale = min(1.0, 900 / max(h, w))
    small = cv2.resize(gray, (max(1, round(w * scale)), max(1, round(h * scale)))) if scale < 1.0 else gray
    edges = cv2.Canny(small, 45, 130)
    min_len = int(min(small.shape) * 0.12)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 180, threshold=45, minLineLength=min_len, maxLineGap=20)
    vertical_slants: list[float] = []
    vertical_lines: list[tuple[float, float, float, float]] = []
    if lines is not None:
        for raw in lines[:, 0, :]:
            x1, y1, x2, y2 = [float(v) for v in raw]
            dx, dy = x2 - x1, y2 - y1
            length = float(np.hypot(dx, dy))
            if length < min_len:
                continue
            angle = abs(float(np.rad2deg(np.arctan2(dy, dx))))
            if 65 <= angle <= 115 and abs(dy) > 10:
                slant = dx / dy
                vertical_slants.append(slant)
                vertical_lines.append((x1, y1, x2, y2))
    if not vertical_slants:
        return {"strength": 0.0, "slant": 0.0, "vp_count": 0, "vps": [], "line_count": 0}

    # Perspective strength: how far verticals depart from parallel.
    slant = float(np.mean(np.abs(vertical_slants)))
    strength = float(clamp((slant - 0.015) / 0.20, 0.0, 1.0))
    vp_count = 0
    vps: list[list[float]] = []
    if len(vertical_lines) >= 3:
        # Intersect all vertical lines with a least-squares point; keep it only
        # when several lines genuinely converge there.
        pts: list[tuple[float, float]] = []
        weights: list[float] = []
        for i in range(len(vertical_lines)):
            for j in range(i + 1, len(vertical_lines)):
                x1, y1, x2, y2 = vertical_lines[i]
                x3, y3, x4, y4 = vertical_lines[j]
                d = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
                if abs(d) < 1e-6:
                    continue
                px = ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / d
                py = ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / d
                if -1.5 * small.shape[1] <= px <= 2.5 * small.shape[1] and -2 * small.shape[0] <= py <= 3 * small.shape[0]:
                    pts.append((px, py))
                    weights.append(1.0)
        if len(pts) >= 2:
            arr = np.array(pts, dtype=np.float32)
            vp = np.median(arr, axis=0)
            spread = float(np.linalg.norm(arr - vp, axis=1).mean())
            if spread < 0.22 * max(small.shape):
                vp_count = 1
                vps.append([round(float(vp[0] / small.shape[1] * w), 1), round(float(vp[1] / small.shape[0] * h), 1)])
    return {"strength": strength, "slant": slant, "vp_count": vp_count, "vps": vps, "line_count": len(vertical_lines)}


def _vignetting(gray: np.ndarray) -> tuple[str, float]:
    h, w = gray.shape[:2]
    y0, y1, x0, x1 = int(h * 0.08), int(h * 0.30), int(w * 0.08), int(w * 0.30)
    corners = np.concatenate(
        [
            gray[y0:y1, x0:x1].ravel(),
            gray[y0:y1, w - x1 : w - x0].ravel(),
            gray[h - y1 : h - y0, x0:x1].ravel(),
            gray[h - y1 : h - y0, w - x1 : w - x0].ravel(),
        ]
    )
    center = gray[int(h * 0.35) : int(h * 0.65), int(w * 0.35) : int(w * 0.65)].ravel()
    if corners.size == 0 or center.size == 0:
        return "no significant vignetting", 1.0
    ratio = float(corners.mean() / max(center.mean(), 1e-6))
    if ratio < 0.82:
        return "noticeable corner darkening (vignetting)", ratio
    if ratio < 0.92:
        return "mild vignetting", ratio
    return "no significant vignetting", ratio


def analyze_camera(
    rgb: np.ndarray,
    subject: SubjectResult,
    composition: CompositionResult,
    composition_extras: dict[str, Any],
    exif: ExifInfo,
) -> tuple[CameraResult, list[Evidence], dict[str, Any]]:
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    edges = edge_energy(gray)
    fmap = focus_map(gray)
    fmap_norm = fmap / (fmap.max() + 1e-9)
    in_focus = fmap_norm >= 0.55
    in_focus_area = float(in_focus.mean())

    mask = composition_extras.get("subject_mask")
    if mask is None:
        mask = composition_extras.get("mask")
    # Camera is called before background in the pipeline, so reconstruct the
    # subject region from its box when no mask was passed.
    if mask is None and subject.primary_box:
        mask = np.zeros((h, w), np.float32)
        x, y, bw, bh = subject.primary_box
        mask[int(y * h) : int((y + bh) * h), int(x * w) : int((x + bw) * w)] = 1.0
    if mask is not None and mask.shape != (h, w):
        mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
    mask_bool = (mask > 0.5) if mask is not None else None

    if mask_bool is not None and mask_bool.any() and (~mask_bool).any():
        fg_sharp = float(edges[mask_bool].mean())
        bg_sharp = float(edges[~mask_bool].mean())
    else:
        center = edges[int(h * 0.25) : int(h * 0.75), int(w * 0.25) : int(w * 0.75)]
        edge_h = max(1, int(h * 0.15))
        outer = np.concatenate([edges[:edge_h].ravel(), edges[-edge_h:].ravel()])
        fg_sharp = float(center.mean()) if center.size else float(edges.mean())
        bg_sharp = float(outer.mean()) if outer.size else fg_sharp
    sharp_ratio = fg_sharp / max(bg_sharp, 1e-4)

    if sharp_ratio >= 3.5 and in_focus_area < 0.40:
        dof = "very shallow depth of field"
        dof_strength = 1.0
    elif sharp_ratio >= 2.2:
        dof = "shallow depth of field"
        dof_strength = 0.75
    elif sharp_ratio >= 1.35:
        dof = "moderate depth of field"
        dof_strength = 0.45
    else:
        dof = "deep focus; most of the frame is sharp"
        dof_strength = 0.15

    # Focus-plane position relative to the subject box.
    if in_focus.any() and subject.primary_box:
        ys, xs = np.where(in_focus)
        fx = float(xs.mean() / max(1, w - 1))
        fy = float(ys.mean() / max(1, h - 1))
        sx, sy = subject.center or [subject.primary_box[0] + subject.primary_box[2] / 2, subject.primary_box[1] + subject.primary_box[3] / 2]
        dist = float(np.hypot(fx - sx, fy - sy))
        if dist <= 0.10:
            focus_plane = "focus plane sits on the primary subject"
        elif fy < sy - 0.10:
            focus_plane = "sharpest detail sits above the subject centre"
        elif fy > sy + 0.10:
            focus_plane = "sharpest detail sits below the subject centre"
        else:
            focus_plane = "sharpest detail is offset from the subject centre"
    else:
        focus_plane = "focus plane not reliably separable"

    persp = _perspective(gray)
    horizon_y = composition_extras.get("lines", {}).get("horizon_y")
    vp = persp["vps"][0] if persp["vps"] else None

    if horizon_y is not None:
        if horizon_y < 0.30:
            angle = "moderately high angle, looking down"
        elif horizon_y > 0.70:
            angle = "low angle, looking slightly upward"
        else:
            angle = "approximately eye level"
        height = "camera above the subject" if horizon_y < 0.30 else ("camera below the subject" if horizon_y > 0.70 else "camera at roughly subject height")
    elif vp and vp[1] < h * 0.25:
        angle = "low angle suggested by upward convergence"
        height = "camera below the subject"
    elif vp and vp[1] > h * 0.75:
        angle = "high angle suggested by downward convergence"
        height = "camera above the subject"
    elif subject.face_count:
        angle = "approximately eye level (inferred from face position)"
        height = "camera at roughly face height"
    else:
        angle = "camera angle not reliably determinable from this frame"
        height = "camera height not reliably determinable"

    # Visual perspective estimate (always computed so EXIF contradictions can be checked).
    if persp["strength"] > 0.55 and subject.area_share > 0.12:
        visual_focal_class = "wide-angle"
        visual_apparent = "apparent wide-angle perspective (inferred)"
    elif dof_strength >= 0.65 and persp["strength"] < 0.35:
        visual_focal_class = "short telephoto"
        visual_apparent = "apparent short-telephoto / portrait-lens perspective (inferred)"
    elif persp["strength"] < 0.2 and dof_strength < 0.4:
        visual_focal_class = "normal"
        visual_apparent = "apparent normal-lens perspective (inferred)"
    else:
        visual_focal_class = "unknown"
        visual_apparent = "apparent focal length cannot be established without EXIF; perspective gives only a broad class"

    # EXIF 35 mm equivalent is observed; physical focal length without crop factor
    # must not be mislabelled as 35 mm equivalent.
    exif_35 = exif.focal_length_35mm
    exif_mm = exif.focal_length_mm
    if exif_35:
        focal_class = (
            "ultra-wide" if exif_35 < 24 else
            "wide-angle" if exif_35 < 40 else
            "normal" if exif_35 <= 60 else
            "short telephoto" if exif_35 <= 135 else "telephoto"
        )
        apparent = f"{int(round(exif_35))} mm (35 mm equivalent) from EXIF"
        lens_note = f"EXIF lens data: {int(round(exif_35))} mm equivalent"
        confidence = 0.98
        focal_category = "observed"
    elif exif_mm:
        focal_class = visual_focal_class
        apparent = f"{exif_mm:g} mm physical focal length from EXIF (35 mm equivalent unknown); {visual_apparent}"
        lens_note = f"EXIF physical focal length: {exif_mm:g} mm"
        confidence = 0.7 if visual_focal_class == "unknown" else 0.75
        focal_category = "observed"
    else:
        focal_class = visual_focal_class
        apparent = visual_apparent
        lens_note = apparent
        confidence = 0.4 if focal_class != "unknown" else 0.25
        focal_category = "inferred"

    if persp["strength"] > 0.55:
        distortion = "visible perspective convergence; verticals lean toward a vanishing point"
    elif persp["strength"] > 0.25:
        distortion = "mild perspective convergence"
    else:
        distortion = "minimal visible geometric distortion"

    if subject.area_share >= 0.35:
        distance = "close to the camera"
    elif subject.area_share >= 0.12:
        distance = "medium-close to the camera"
    elif subject.area_share >= 0.04:
        distance = "medium distance"
    else:
        distance = "distant within the scene"

    vignette_text, vignette_ratio = _vignetting(gray)
    roll = float(composition_extras.get("lines", {}).get("roll", 0.0) or 0.0)
    lens_character_parts = [apparent, dof]
    if persp["strength"] > 0.35:
        lens_character_parts.append(distortion)
    lens_character = "; ".join(lens_character_parts)

    exif_focal_display = (
        f"{exif_35:g} mm (35 mm eq)" if exif_35 else (f"{exif_mm:g} mm" if exif_mm else None)
    )
    exif_summary = None
    if any([exif.make, exif.model, exif.lens, exif_35, exif_mm, exif.f_number, exif.exposure_time, exif.iso]):
        exif_summary = ", ".join(
            str(v) for v in [
                " ".join(filter(None, [exif.make, exif.model])),
                exif.lens,
                exif_focal_display,
                f"f/{exif.f_number:g}" if exif.f_number else None,
                exif.exposure_time,
                f"ISO {exif.iso}" if exif.iso else None,
            ] if v
        )

    result = CameraResult(
        angle=angle,
        camera_height=height,
        roll_degrees=round(roll, 2),
        perspective=(
            "strong converging perspective" if persp["strength"] > 0.55
            else "moderate perspective" if persp["strength"] > 0.25
            else "compressed / near-orthographic perspective"
        ),
        perspective_strength=round(float(persp["strength"]), 3),
        apparent_focal_length=apparent,
        focal_length_class=focal_class,
        focal_length_35mm_exif=exif_35,
        lens_character=lens_character,
        distortion=distortion,
        depth_of_field=dof,
        dof_strength=round(dof_strength, 3),
        focus_plane=focus_plane,
        in_focus_area=round(in_focus_area, 3),
        subject_distance=distance,
        vanishing_point_count=int(persp["vp_count"]),
        vanishing_points=persp["vps"],
        vignetting=vignette_text,
        exif_summary=exif_summary,
        vertical_line_count=persp["line_count"],
        perspective_slant=round(float(persp["slant"]), 4),
        focus_map=[[round(float(v), 4) for v in row] for row in fmap_norm.tolist()],
        vignette_ratio=round(vignette_ratio, 3),
    )

    evidence = [
        Evidence(
            claim=f"Depth of field reads as {dof} (subject/background sharpness ratio {sharp_ratio:.2f}, in-focus area {in_focus_area:.0%})",
            value=round(sharp_ratio, 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.66,
            source="tile focus map + foreground/background edge energy",
            module="camera",
        ),
        Evidence(
            claim=f"Focus plane: {focus_plane}",
            value=focus_plane,
            category=EvidenceCategory.INFERRED,
            confidence=0.55,
            source="focus-energy centroid vs subject centre",
            module="camera",
        ),
        Evidence(
            claim=f"Camera angle: {angle}; {height}",
            value=angle,
            category=EvidenceCategory.INFERRED,
            confidence=0.5 if horizon_y is not None else 0.32,
            source="horizon position + vanishing geometry",
            module="camera",
        ),
        Evidence(
            claim=f"Perspective: {result.perspective} (strength {persp['strength']:.2f}); {distortion}",
            value=round(float(persp["strength"]), 3),
            category=EvidenceCategory.INFERRED,
            confidence=0.55,
            source="vertical line convergence",
            module="camera",
        ),
        Evidence(
            claim=f"Lens appearance: {apparent}",
            value=focal_class,
            category=EvidenceCategory.OBSERVED if focal_category == "observed" else EvidenceCategory.INFERRED,
            confidence=confidence,
            source="EXIF" if focal_category == "observed" else "perspective + depth-of-field heuristics",
            module="camera",
        ),
        Evidence(
            claim=f"Apparent subject distance: {distance}",
            value=distance,
            category=EvidenceCategory.INFERRED,
            confidence=0.5,
            source="subject scale in frame",
            module="camera",
        ),
    ]
    if exif_35:
        evidence.append(
            Evidence(
                claim=f"Exact 35 mm equivalent focal length is confirmed by EXIF: {exif_35:g} mm",
                value=exif_35,
                category=EvidenceCategory.OBSERVED,
                confidence=0.99,
                source="exif",
                module="camera",
            )
        )
    elif exif_mm:
        evidence.append(
            Evidence(
                claim=f"Physical focal length is confirmed by EXIF: {exif_mm:g} mm (35 mm equivalent not recorded)",
                value=exif_mm,
                category=EvidenceCategory.OBSERVED,
                confidence=0.99,
                source="exif",
                module="camera",
            )
        )
    else:
        evidence.append(
            Evidence(
                claim="Exact focal length and camera model cannot be established from the pixels; no EXIF camera data is present",
                value=None,
                category=EvidenceCategory.UNCERTAIN,
                confidence=0.9,
                source="exif",
                module="camera",
            )
        )
    if persp["vp_count"]:
        evidence.append(
            Evidence(
                claim=f"{persp['vp_count']} vanishing point cluster detected from {persp['line_count']} near-vertical lines",
                value=persp["vps"],
                category=EvidenceCategory.OBSERVED,
                confidence=0.45,
                source="Hough line intersections",
                module="camera",
            )
        )

    extras = {
        "focus_map": fmap_norm,
        "in_focus": in_focus,
        "mask": mask_bool,
        "perspective": persp,
        "visual_focal_class": visual_focal_class,
    }
    return result, evidence, extras
