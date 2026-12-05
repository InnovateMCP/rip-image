"""File, dimension and EXIF evidence."""

from __future__ import annotations

from fractions import Fraction
from typing import Iterable

from ..image_io import LoadedImage
from ..models import Evidence, EvidenceCategory, ExifInfo, MetadataResult

COMMON_RATIOS = [
    (1, 1), (2, 3), (3, 2), (3, 4), (4, 3), (4, 5), (5, 4),
    (5, 7), (7, 5), (16, 9), (9, 16), (16, 10), (10, 16), (21, 9), (9, 21),
]

BIT_DEPTHS = {
    "1": 1,
    "L": 8,
    "LA": 8,
    "P": 8,
    "PA": 8,
    "RGB": 8,
    "RGBA": 8,
    "CMYK": 8,
    "YCbCr": 8,
    "LAB": 8,
    "HSV": 8,
    "I;16": 16,
    "I;16L": 16,
    "I;16B": 16,
    "I": 32,
    "F": 32,
}


def aspect_label(width: int, height: int) -> tuple[str, float]:
    if not width or not height:
        return "unknown", 0.0
    decimal = width / height
    best = min(COMMON_RATIOS, key=lambda r: abs(decimal - r[0] / r[1]))
    best_value = best[0] / best[1]
    if abs(decimal - best_value) <= 0.012:
        return f"{best[0]}:{best[1]}", round(decimal, 4)
    frac = Fraction(width, height).limit_denominator(60)
    if abs(decimal - float(frac)) <= 0.004:
        return f"{frac.numerator}:{frac.denominator}", round(decimal, 4)
    return f"{width}:{height}", round(decimal, 4)


def frame_orientation(width: int, height: int) -> str:
    if width == height:
        return "square"
    return "landscape" if width > height else "portrait"


def _exif_evidence(exif: ExifInfo) -> Iterable[Evidence]:
    checks = [
        ("Camera make", exif.make, "EXIF Make"),
        ("Camera model", exif.model, "EXIF Model"),
        ("Lens", exif.lens, "EXIF LensModel"),
        ("Focal length", exif.focal_length_mm, "EXIF FocalLength"),
        ("35 mm equivalent focal length", exif.focal_length_35mm, "EXIF FocalLengthIn35mmFilm"),
        ("Aperture", exif.f_number, "EXIF FNumber"),
        ("Exposure time", exif.exposure_time, "EXIF ExposureTime"),
        ("ISO", exif.iso, "EXIF ISOSpeedRatings"),
        ("Capture date", exif.datetime_original, "EXIF DateTimeOriginal"),
    ]
    for label, value, source in checks:
        if value in (None, ""):
            continue
        unit = ""
        if label == "Focal length":
            unit = " mm"
        elif label == "35 mm equivalent focal length":
            unit = " mm"
        elif label == "Aperture":
            unit = f"/{value:g}" if isinstance(value, (int, float)) else ""
            yield Evidence(
                claim=f"EXIF aperture f{unit}",
                value=value,
                category=EvidenceCategory.OBSERVED,
                confidence=0.99,
                source="exif",
                module="metadata",
            )
            continue
        yield Evidence(
            claim=f"{label}: {value}{unit}",
            value=value,
            category=EvidenceCategory.OBSERVED,
            confidence=0.99,
            source="exif",
            module="metadata",
        )


def analyze_metadata(loaded: LoadedImage) -> tuple[MetadataResult, list[Evidence]]:
    width, height = loaded.width, loaded.height
    ratio_label, ratio_decimal = aspect_label(width, height)
    orientation = frame_orientation(width, height)
    exif = ExifInfo(
        make=loaded.exif.get("make"),
        model=loaded.exif.get("model"),
        lens=loaded.exif.get("lens"),
        focal_length_mm=loaded.exif.get("focal_length_mm"),
        focal_length_35mm=loaded.exif.get("focal_length_35mm"),
        f_number=loaded.exif.get("f_number"),
        exposure_time=loaded.exif.get("exposure_time"),
        iso=loaded.exif.get("iso"),
        datetime_original=loaded.exif.get("datetime_original") or loaded.exif.get("datetime"),
        software=loaded.exif.get("software"),
        flash=loaded.exif.get("flash"),
        white_balance=loaded.exif.get("white_balance"),
        color_space=loaded.exif.get("color_space"),
        orientation_tag=loaded.orientation_tag,
    )

    meta = MetadataResult(
        file_name=loaded.path.name,
        extension=loaded.path.suffix.lower(),
        file_size_bytes=loaded.file_size_bytes,
        format=loaded.format,
        mode=loaded.mode,
        width=width,
        height=height,
        megapixels=round(width * height / 1_000_000, 2),
        aspect_ratio=ratio_label,
        aspect_decimal=ratio_decimal,
        orientation=orientation,
        orientation_tag=loaded.orientation_tag,
        dpi_x=loaded.dpi[0] if loaded.dpi else None,
        dpi_y=loaded.dpi[1] if loaded.dpi else None,
        has_alpha=loaded.has_alpha,
        is_animated=loaded.is_animated,
        frame_count=loaded.frame_count,
        bit_depth=BIT_DEPTHS.get(loaded.mode),
        icc_profile_present=loaded.icc_profile_present,
        exif_present=bool(loaded.exif),
        gps_present=bool(loaded.exif.get("gps_present")),
        exif=exif,
        exif_orientation=loaded.orientation,
        orientation_transposed=loaded.orientation_transposed,
        analysis_width=loaded.analysis_width,
        analysis_height=loaded.analysis_height,
        warnings=loaded.warnings,
    )

    evidence: list[Evidence] = [
        Evidence(
            claim=f"Original dimensions: {width} x {height} px ({meta.megapixels} MP)",
            value={"width": width, "height": height},
            category=EvidenceCategory.OBSERVED,
            confidence=1.0,
            source="pixel_measurement",
            module="metadata",
        ),
        Evidence(
            claim=f"Aspect ratio: {ratio_label} ({ratio_decimal:.4f})",
            value=ratio_decimal,
            category=EvidenceCategory.OBSERVED,
            confidence=1.0,
            source="pixel_measurement",
            module="metadata",
        ),
        Evidence(
            claim=f"File format: {loaded.format}; colour mode: {loaded.mode}",
            value=loaded.format,
            category=EvidenceCategory.OBSERVED,
            confidence=1.0,
            source="file_header",
            module="metadata",
        ),
        Evidence(
            claim=f"Frame orientation: {orientation}",
            value=orientation,
            category=EvidenceCategory.OBSERVED,
            confidence=1.0,
            source="pixel_measurement",
            module="metadata",
        ),
    ]
    if loaded.orientation_tag:
        evidence.append(
            Evidence(
                claim=f"EXIF orientation tag {loaded.orientation_tag}: {loaded.orientation}",
                value=loaded.orientation_tag,
                category=EvidenceCategory.OBSERVED,
                confidence=1.0,
                source="exif",
                module="metadata",
            )
        )
    if loaded.exif:
        evidence.extend(_exif_evidence(exif))
    else:
        evidence.append(
            Evidence(
                claim="No EXIF metadata is present; camera, lens and exposure cannot be confirmed from the file",
                value=None,
                category=EvidenceCategory.UNCERTAIN,
                confidence=0.95,
                source="exif",
                module="metadata",
            )
        )
    if loaded.exif.get("gps_present"):
        evidence.append(
            Evidence(
                claim="GPS metadata is present but coordinates are intentionally not exported",
                value=True,
                category=EvidenceCategory.OBSERVED,
                confidence=1.0,
                source="exif",
                module="metadata",
            )
        )
    return meta, evidence
