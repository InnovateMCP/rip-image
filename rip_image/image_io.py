"""Image loading, validation, orientation handling and pixel access.

Pillow owns decoding and EXIF orientation; NumPy owns measurement. All analysis
happens on a bounded-size RGB copy, while the exported reference keeps the full
oriented image.
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ExifTags, ImageOps, UnidentifiedImageError

from .errors import CorruptImageError, ImageTooLargeError, InputError, UnsupportedFormatError

# Formats a still-image analyser can meaningfully read. Animated formats are
# accepted using their first frame, with that fact reported in metadata.
SUPPORTED_FORMATS = {"JPEG", "MPO", "PNG", "WEBP", "TIFF", "BMP", "GIF", "PPM", "JPEG2000"}

ORIENTATION_NAMES = {
    1: "normal",
    2: "mirrored horizontally",
    3: "rotated 180 degrees",
    4: "mirrored vertically",
    5: "mirrored horizontally and rotated 90 degrees clockwise",
    6: "rotated 90 degrees clockwise",
    7: "mirrored horizontally and rotated 90 degrees counter-clockwise",
    8: "rotated 90 degrees counter-clockwise",
}

MAX_PIXELS = 320_000_000


@dataclass
class LoadedImage:
    path: Path
    pil: Image.Image
    analysis_rgb: np.ndarray
    width: int
    height: int
    analysis_width: int
    analysis_height: int
    format: str
    mode: str
    file_size_bytes: int
    sha256: str
    orientation_tag: int | None
    orientation: str
    exif: dict[str, Any]
    info: dict[str, Any]
    has_alpha: bool
    is_animated: bool
    frame_count: int
    icc_profile_present: bool
    dpi: tuple[float, float] | None
    orientation_transposed: bool = False
    warnings: list[str] = field(default_factory=list)

    @property
    def scale(self) -> float:
        return self.analysis_width / self.width if self.width else 1.0

    def thumbnail(self, max_side: int = 900) -> Image.Image:
        img = self.pil.copy()
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        return img


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _rational_to_float(value: Any) -> float | None:
    try:
        if hasattr(value, "numerator") and hasattr(value, "denominator"):
            if value.denominator == 0:
                return None
            return float(value.numerator) / float(value.denominator)
        if isinstance(value, tuple) and len(value) == 2:
            if value[1] == 0:
                return None
            return float(value[0]) / float(value[1])
        return float(value)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    text = str(value).replace("\x00", "").strip()
    return text or None


def read_exif(img: Image.Image) -> dict[str, Any]:
    """Flatten useful EXIF fields, including the Exif IFD where lens data lives.

    GPS coordinates are deliberately not returned: only their presence is
    recorded elsewhere. Metadata output should not leak a photographer's home.
    """
    out: dict[str, Any] = {}
    try:
        exif = img.getexif()
    except Exception:  # noqa: BLE001 - malformed EXIF must not kill analysis
        return out
    if not exif:
        return out

    tag_name = {v: k for k, v in ExifTags.TAGS.items()}
    for tag_id, value in exif.items():
        name = ExifTags.TAGS.get(tag_id, str(tag_id))
        if name == "GPSInfo":
            out["gps_present"] = bool(value)
            continue
        if name == "ExifOffset":
            continue
        out[name] = value

    try:
        exif_ifd = exif.get_ifd(ExifTags.IFD.Exif)
        for tag_id, value in exif_ifd.items():
            name = ExifTags.TAGS.get(tag_id, str(tag_id))
            if name == "GPSInfo" or tag_id == tag_name.get("GPSInfo"):
                out["gps_present"] = bool(value)
                continue
            out.setdefault(name, value)
    except Exception:  # noqa: BLE001
        pass

    try:
        gps_ifd = exif.get_ifd(ExifTags.IFD.GPSInfo)
        if gps_ifd:
            out["gps_present"] = True
    except Exception:  # noqa: BLE001
        pass

    # Some writers store GPS inside the Exif IFD under its numeric tag.
    gps_tag_str = str(tag_name.get("GPSInfo", ""))
    if "GPSInfo" in out or (gps_tag_str and gps_tag_str in out):
        out["gps_present"] = True
        out.pop("GPSInfo", None)
        out.pop(gps_tag_str, None)

    normalized: dict[str, Any] = {}
    mapping = {
        "Make": "make",
        "Model": "model",
        "LensModel": "lens",
        "LensMake": "lens_make",
        "FocalLength": "focal_length_mm",
        "FocalLengthIn35mmFilm": "focal_length_35mm",
        "FNumber": "f_number",
        "ExposureTime": "exposure_time",
        "ISOSpeedRatings": "iso",
        "PhotographicSensitivity": "iso",
        "DateTimeOriginal": "datetime_original",
        "DateTime": "datetime",
        "Software": "software",
        "Flash": "flash",
        "WhiteBalance": "white_balance",
        "ColorSpace": "color_space",
        "Orientation": "orientation_tag",
        "GPSInfo": "gps_present",
    }
    for src, dst in mapping.items():
        if src in out:
            normalized[dst] = out[src]
    if out.get("gps_present"):
        normalized["gps_present"] = True

    for key in ("focal_length_mm", "f_number"):
        if key in normalized:
            normalized[key] = _rational_to_float(normalized[key])
    if "focal_length_35mm" in normalized:
        try:
            normalized["focal_length_35mm"] = int(float(normalized["focal_length_35mm"]))
        except (TypeError, ValueError):
            normalized.pop("focal_length_35mm", None)
    if "exposure_time" in normalized:
        seconds = _rational_to_float(normalized["exposure_time"])
        if seconds is not None:
            recip = round(1 / seconds) if seconds > 0 else 0
            if 0 < seconds <= 0.5 and recip >= 2 and abs(seconds - 1.0 / recip) / seconds <= 0.08:
                normalized["exposure_time"] = f"1/{recip} s"
            else:
                normalized["exposure_time"] = f"{seconds:g} s"
        else:
            normalized["exposure_time"] = _clean_text(normalized["exposure_time"])
    if "iso" in normalized:
        try:
            normalized["iso"] = int(normalized["iso"])
        except (TypeError, ValueError):
            normalized.pop("iso", None)
    if "flash" in normalized:
        raw = normalized["flash"]
        normalized["flash"] = "fired" if isinstance(raw, int) and raw & 1 else ("not fired" if isinstance(raw, int) else _clean_text(raw))
    if "white_balance" in normalized:
        raw = normalized["white_balance"]
        normalized["white_balance"] = {0: "auto", 1: "manual"}.get(raw, _clean_text(raw))
    if "color_space" in normalized:
        raw = normalized["color_space"]
        normalized["color_space"] = {1: "sRGB", 65535: "uncalibrated"}.get(raw, _clean_text(raw))
    for key in ("make", "model", "lens", "software", "datetime_original", "datetime"):
        if key in normalized:
            normalized[key] = _clean_text(normalized[key])
    if "gps_present" in normalized:
        normalized["gps_present"] = bool(normalized["gps_present"])
    return normalized


def _orientation(img: Image.Image, exif: dict[str, Any]) -> tuple[int | None, str]:
    tag = exif.get("orientation_tag")
    try:
        tag = int(tag) if tag is not None else None
    except (TypeError, ValueError):
        tag = None
    if tag is None or tag == 1:
        return tag, "normal"
    return tag, ORIENTATION_NAMES.get(tag, f"orientation tag {tag}")


def _to_analysis_rgb(img: Image.Image) -> Image.Image:
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        base = img.convert("RGBA")
        background = Image.new("RGBA", base.size, (255, 255, 255, 255))
        return Image.alpha_composite(background, base).convert("RGB")
    if img.mode == "CMYK":
        return img.convert("RGB")
    return img.convert("RGB")


def _full_oriented_pil(img: Image.Image) -> Image.Image:
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        return img.convert("RGBA")
    if img.mode not in ("RGB", "L"):
        return img.convert("RGB")
    return img.copy()


def load_image(path: str | Path, *, max_side: int = 1600, apply_orientation: bool = True) -> LoadedImage:
    path = Path(path).expanduser()
    if not path.exists():
        raise InputError(f"image not found: {path}")
    if not path.is_file():
        raise InputError(f"not a file: {path}")
    size = path.stat().st_size
    if size <= 0:
        raise CorruptImageError(f"image file is empty: {path}")
    if max_side < 128:
        raise InputError("max_side must be at least 128 pixels")

    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    try:
        with Image.open(path) as probe:
            fmt = (probe.format or "").upper()
            if fmt not in SUPPORTED_FORMATS:
                raise UnsupportedFormatError(
                    f"unsupported image format {fmt or 'unknown'}; supported: {', '.join(sorted(SUPPORTED_FORMATS))}"
                )
            probe.verify()
    except UnsupportedFormatError:
        raise
    except Image.DecompressionBombError as exc:
        raise ImageTooLargeError(
            f"image exceeds the {MAX_PIXELS:,}-pixel safety limit; resize it before analysis"
        ) from exc
    except UnidentifiedImageError as exc:
        raise UnsupportedFormatError(f"Pillow cannot identify this file as an image: {path.name}") from exc
    except (OSError, ValueError) as exc:
        raise CorruptImageError(f"corrupt or unreadable image: {path.name}: {exc}") from exc

    try:
        with Image.open(path) as img:
            img.load()
            frame_count = int(getattr(img, "n_frames", 1) or 1)
            is_animated = frame_count > 1
            if is_animated:
                img.seek(0)
                img.load()

            fmt = (img.format or path.suffix.lstrip(".")).upper()
            mode = img.mode
            exif = read_exif(img)
            orientation_tag, orientation = _orientation(img, exif)
            width, height = img.size
            has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
            icc_present = bool(img.info.get("icc_profile"))
            dpi = img.info.get("dpi")
            info = dict(img.info)
            pil = ImageOps.exif_transpose(img) if apply_orientation else img.copy()
    except (OSError, ValueError) as exc:
        raise CorruptImageError(f"corrupt or unreadable image: {path.name}: {exc}") from exc

    if isinstance(dpi, tuple) and len(dpi) >= 2:
        try:
            dpi = (float(dpi[0]), float(dpi[1]))
        except (TypeError, ValueError):
            dpi = None
    else:
        dpi = None

    warnings: list[str] = []
    if has_alpha:
        warnings.append("Transparency was composited over white for pixel analysis; the exported reference keeps alpha.")
    if is_animated:
        warnings.append(f"Animated image ({frame_count} frames): only the first frame was analysed.")

    transposed = apply_orientation and (pil.size != (width, height) or (orientation_tag or 1) != 1)
    pil = _full_oriented_pil(pil)
    width, height = pil.size

    rgb = _to_analysis_rgb(pil)
    analysis = rgb.copy()
    analysis.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    arr = np.asarray(analysis, dtype=np.uint8)

    return LoadedImage(
        path=path,
        pil=pil,
        analysis_rgb=arr,
        width=width,
        height=height,
        analysis_width=arr.shape[1],
        analysis_height=arr.shape[0],
        format=fmt,
        mode=mode,
        file_size_bytes=size,
        sha256=_hash_file(path),
        orientation_tag=orientation_tag,
        orientation=orientation,
        exif=exif,
        info=info,
        has_alpha=has_alpha,
        is_animated=is_animated,
        frame_count=frame_count,
        icc_profile_present=icc_present,
        dpi=dpi,
        orientation_transposed=transposed,
        warnings=warnings,
    )


def save_reference(loaded: LoadedImage, path: str | Path) -> Path:
    """Save the full oriented reference as PNG (alpha preserved when present)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    loaded.pil.save(path, format="PNG", optimize=False)
    return path


def save_preview(loaded: LoadedImage, path: str | Path, *, max_side: int = 960, quality: int = 86) -> Path:
    """A compact JPEG preview for the self-contained HTML report."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img = loaded.thumbnail(max_side)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.save(path, format="JPEG", quality=quality, optimize=True)
    return path


def image_data_uri(img: Image.Image, *, fmt: str = "JPEG", quality: int = 86) -> str:
    import base64

    buffer = io.BytesIO()
    if fmt.upper() == "JPEG" and img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.save(buffer, format=fmt, quality=quality, optimize=True) if fmt.upper() == "JPEG" else img.save(buffer, format=fmt)
    mime = "image/jpeg" if fmt.upper() == "JPEG" else "image/png"
    return f"data:{mime};base64,{base64.b64encode(buffer.getvalue()).decode('ascii')}"


def crop_normalized(loaded: LoadedImage, box: list[float], *, padding: float = 0.06) -> Image.Image:
    """Crop a normalized [x, y, w, h] box with padding, in full-resolution space."""
    x, y, w, h = box
    x0 = max(0.0, x - padding)
    y0 = max(0.0, y - padding)
    x1 = min(1.0, x + w + padding)
    y1 = min(1.0, y + h + padding)
    px = (int(x0 * loaded.width), int(y0 * loaded.height), int(x1 * loaded.width), int(y1 * loaded.height))
    if px[2] <= px[0] or px[3] <= px[1]:
        return loaded.pil.copy()
    return loaded.pil.crop(px)
