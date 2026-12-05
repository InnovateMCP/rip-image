"""Shared pixel maths for the analysis modules."""

from __future__ import annotations

from typing import Iterable

import cv2
import numpy as np


def to_gray(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)


def to_lab(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)


def to_hsv(rgb: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)


def linear_luminance(rgb: np.ndarray) -> np.ndarray:
    """Relative luminance in linear light (Rec. 709), float32 0..1."""
    arr = rgb.astype(np.float32) / 255.0
    linear = np.where(arr <= 0.04045, arr / 12.92, ((arr + 0.055) / 1.055) ** 2.4)
    return (0.2126 * linear[..., 0] + 0.7152 * linear[..., 1] + 0.0722 * linear[..., 2]).astype(np.float32)


def resize_long_side(rgb: np.ndarray, max_side: int) -> np.ndarray:
    h, w = rgb.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale >= 1.0:
        return rgb
    return cv2.resize(rgb, (max(1, round(w * scale)), max(1, round(h * scale))), interpolation=cv2.INTER_AREA)


def edge_energy(gray: np.ndarray) -> np.ndarray:
    return np.abs(cv2.Laplacian(gray.astype(np.float32), cv2.CV_32F))


def edge_mask(gray: np.ndarray, percentile: float = 88.0) -> np.ndarray:
    energy = edge_energy(gray)
    threshold = float(np.percentile(energy, percentile))
    return (energy >= threshold).astype(np.uint8)


def entropy(gray: np.ndarray) -> float:
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256]).ravel()
    total = hist.sum()
    if total <= 0:
        return 0.0
    p = hist / total
    p = p[p > 0]
    return float(-(p * np.log2(p)).sum() / 8.0)


def normalized_box_to_pixels(box: Iterable[float], width: int, height: int) -> list[int]:
    x, y, w, h = [float(v) for v in box]
    return [
        max(0, min(width - 1, round(x * width))),
        max(0, min(height - 1, round(y * height))),
        max(1, round(w * width)),
        max(1, round(h * height)),
    ]


def mask_from_box(box: list[float], width: int, height: int, *, feather: int = 0) -> np.ndarray:
    mask = np.zeros((height, width), np.uint8)
    x, y, w, h = normalized_box_to_pixels(box, width, height)
    cv2.rectangle(mask, (x, y), (min(width - 1, x + w), min(height - 1, y + h)), 255, -1)
    if feather > 0:
        mask = cv2.GaussianBlur(mask, (0, 0), max(1, feather))
    return mask


def mask_mean(values: np.ndarray, mask: np.ndarray) -> float:
    if mask.dtype != bool:
        mask = mask.astype(bool)
    if not mask.any():
        return float("nan")
    return float(values[mask].mean())


def quadrant_means(values: np.ndarray) -> dict[str, float]:
    h, w = values.shape[:2]
    return {
        "top_left": float(values[: h // 2, : w // 2].mean()),
        "top_right": float(values[: h // 2, w // 2 :].mean()),
        "bottom_left": float(values[h // 2 :, : w // 2].mean()),
        "bottom_right": float(values[h // 2 :, w // 2 :].mean()),
    }


def grid_means(values: np.ndarray, rows: int = 6, cols: int = 6) -> np.ndarray:
    h, w = values.shape[:2]
    out = np.zeros((rows, cols), np.float32)
    for r in range(rows):
        for c in range(cols):
            cell = values[r * h // rows : (r + 1) * h // rows, c * w // cols : (c + 1) * w // cols]
            out[r, c] = float(cell.mean()) if cell.size else 0.0
    return out


def dominant_gradient_direction(values: np.ndarray) -> tuple[float, float]:
    """Orientation (degrees, image coordinates) and strength of the luminance gradient."""
    gy, gx = np.gradient(values.astype(np.float32))
    magnitude = np.hypot(gx, gy)
    if float(magnitude.sum()) <= 1e-9:
        return 0.0, 0.0
    angle = np.rad2deg(np.arctan2(gy, gx))
    # Circular mean weighted by gradient magnitude.
    sin_sum = float((np.sin(np.deg2rad(angle)) * magnitude).sum())
    cos_sum = float((np.cos(np.deg2rad(angle)) * magnitude).sum())
    mean_angle = float(np.rad2deg(np.arctan2(sin_sum, cos_sum)))
    strength = float(magnitude.mean() / (magnitude.max() + 1e-9))
    return mean_angle, strength


def direction_name(angle_degrees: float | None) -> str:
    """Image-coordinate angle (0 = right, 90 = down) to a readable direction."""
    if angle_degrees is None:
        return "not determinable"
    angle = angle_degrees % 360.0
    names = [
        (22.5, "from the right"),
        (67.5, "from the lower right"),
        (112.5, "from below"),
        (157.5, "from the lower left"),
        (202.5, "from the left"),
        (247.5, "from the upper left"),
        (292.5, "from above"),
        (337.5, "from the upper right"),
        (360.0, "from the right"),
    ]
    for limit, name in names:
        if angle < limit:
            return name
    return "from the right"


def hex_color(rgb: Iterable[int]) -> str:
    r, g, b = [max(0, min(255, int(round(v)))) for v in rgb]
    return f"#{r:02x}{g:02x}{b:02x}"


def rgb_to_lab(rgb: Iterable[float]) -> tuple[float, float, float]:
    arr = np.array([[list(rgb)]], dtype=np.float32)
    lab = cv2.cvtColor(arr, cv2.COLOR_RGB2LAB)[0, 0]
    return float(lab[0] * 100 / 255), float(lab[1] - 128), float(lab[2] - 128)


def rgb_to_hsv(rgb: Iterable[float]) -> tuple[float, float, float]:
    arr = np.array([[list(rgb)]], dtype=np.float32)
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)[0, 0]
    return float(hsv[0] * 2), float(hsv[1] / 255), float(hsv[2] / 255)
