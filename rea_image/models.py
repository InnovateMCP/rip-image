"""Typed contracts shared by the analysis engine, exports, CLI and MCP server.

The models deliberately separate measurement from interpretation. Every module
carries its own evidence list; the top-level result also carries a deduplicated
evidence ledger and explicit contradictions/uncertainties.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


SCHEMA_VERSION = "1.0"


class EvidenceCategory(str, Enum):
    OBSERVED = "observed"
    INFERRED = "inferred"
    UNCERTAIN = "uncertain"


class Evidence(BaseModel):
    """One claim plus how it was established.

    `observed` means directly visible or measured. `inferred` means a reading
    supported by visual evidence. `uncertain` means the image cannot settle it.
    """

    model_config = ConfigDict(extra="allow")

    claim: str
    value: Any | None = None
    category: EvidenceCategory = EvidenceCategory.INFERRED
    confidence: float = Field(default=0.6, ge=0.0, le=1.0)
    source: str = "pixel_measurement"
    module: str = ""
    detail: str = ""

    @field_validator("claim")
    @classmethod
    def _claim_not_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("claim must not be empty")
        return value


class SourceInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    filename: str
    path: str | None = None
    sha256: str
    format: str
    width: int
    height: int
    analysis_width: int
    analysis_height: int
    file_size_bytes: int


class ExifInfo(BaseModel):
    model_config = ConfigDict(extra="allow")

    make: str | None = None
    model: str | None = None
    lens: str | None = None
    focal_length_mm: float | None = None
    focal_length_35mm: float | None = None
    f_number: float | None = None
    exposure_time: str | None = None
    iso: int | None = None
    datetime_original: str | None = None
    software: str | None = None
    flash: str | None = None
    white_balance: str | None = None
    color_space: str | None = None
    orientation_tag: int | None = None


class MetadataResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    file_name: str
    extension: str
    file_size_bytes: int
    format: str
    mode: str
    width: int
    height: int
    megapixels: float
    aspect_ratio: str
    aspect_decimal: float
    orientation: str
    orientation_tag: int | None = None
    dpi_x: float | None = None
    dpi_y: float | None = None
    has_alpha: bool = False
    is_animated: bool = False
    frame_count: int = 1
    bit_depth: int | None = None
    icc_profile_present: bool = False
    exif_present: bool = False
    gps_present: bool = False
    gps_redacted: bool = True
    exif: ExifInfo = Field(default_factory=ExifInfo)


class Swatch(BaseModel):
    model_config = ConfigDict(extra="allow")

    hex: str
    rgb: list[int]
    name: str
    share: float = Field(ge=0.0, le=1.0)
    role: Literal["dominant", "secondary", "accent", "background"] = "dominant"
    lightness: float = Field(default=0.0, ge=0.0, le=1.0)
    saturation: float = Field(default=0.0, ge=0.0, le=1.0)


class ColorResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    dominant_colors: list[Swatch] = Field(default_factory=list)
    secondary_colors: list[Swatch] = Field(default_factory=list)
    accent_colors: list[Swatch] = Field(default_factory=list)
    color_count: int = 0
    saturation: float = 0.0
    contrast: float = 0.0
    brightness: float = 0.0
    dynamic_range: float = 0.0
    black_point: float = 0.0
    white_point: float = 0.0
    shadow_tint: str = "neutral"
    highlight_tint: str = "neutral"
    color_temperature: str = "neutral"
    temperature_kelvin_estimate: int | None = None
    white_balance: str = "neutral"
    grading_style: str = "natural"
    tonal_style: str = "balanced"
    mean_rgb: list[float] = Field(default_factory=list)
    mean_lab: list[float] = Field(default_factory=list)
    histogram: dict[str, list[float]] = Field(default_factory=dict)
    hue_distribution: dict[str, float] = Field(default_factory=dict)
    notes: str = ""


class SubjectResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    primary_box: list[float] | None = None
    box_pixels: list[int] | None = None
    area_share: float = 0.0
    center: list[float] | None = None
    placement: str = "center"
    isolation: float = 0.0
    mask_available: bool = False
    subject_sharpness_ratio: float = 1.0
    color_contrast: float = 0.0
    secondary_regions: list[dict[str, Any]] = Field(default_factory=list)
    face_count: int = 0
    face_boxes: list[list[float]] = Field(default_factory=list)
    semantic_kind: str | None = None
    notes: str = ""


class CompositionResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    subject_box: list[float] | None = None
    subject_center: list[float] | None = None
    subject_placement: str = "center"
    subject_scale: str = "medium"
    rule_of_thirds: str = "not determinable"
    thirds_distance: float | None = None
    symmetry: str = "asymmetric"
    symmetry_score: float = 0.0
    negative_space: float = 0.0
    balance: str = "balanced"
    balance_left_right: float = 0.5
    balance_top_bottom: float = 0.5
    visual_mass: list[float] | None = None
    framing: str = "moderate framing"
    crop: str = "uncropped subject"
    horizon: str | None = None
    leading_lines: bool = False
    line_angle: float | None = None
    vanishing_point_hint: str | None = None
    depth_layers: str = "single plane"
    background_complexity: str = "moderate"
    edge_density: float = 0.0
    visual_balance_score: float = 0.5
    notes: str = ""


class CameraResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    angle: str = "not determinable"
    camera_height: str = "not determinable"
    roll_degrees: float = 0.0
    perspective: str = "not determinable"
    perspective_strength: float = 0.0
    apparent_focal_length: str = "not determinable"
    focal_length_class: str = "unknown"
    focal_length_35mm_exif: float | None = None
    lens_character: str = "not determinable"
    distortion: str = "minimal visible distortion"
    depth_of_field: str = "not determinable"
    dof_strength: float = 0.0
    focus_plane: str = "not determinable"
    in_focus_area: float = 0.0
    subject_distance: str = "not determinable"
    vanishing_point_count: int = 0
    vanishing_points: list[list[float]] = Field(default_factory=list)
    vignetting: str = "not significant"
    exif_summary: str | None = None
    notes: str = ""


class LightingResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    key_light_direction: str = "not determinable"
    key_light_angle_degrees: float | None = None
    light_quality: str = "not determinable"
    contrast_ratio: str = "not determinable"
    contrast_stops: float | None = None
    fill: str = "not determinable"
    rim_light: str = "not detected"
    ambient_light: str = "not determinable"
    shadow_direction: str = "not determinable"
    shadow_softness: str = "not determinable"
    shadow_length: str = "not determinable"
    highlights: str = "not determinable"
    clipped_highlights_pct: float = 0.0
    clipped_shadows_pct: float = 0.0
    exposure: str = "balanced"
    color_temperature: str = "neutral"
    temperature_kelvin_estimate: int | None = None
    natural_or_artificial: str = "not determinable"
    reflections: str = "no clear specular reflections detected"
    light_sources: list[str] = Field(default_factory=list)
    lighting_pattern: str = "not determinable"
    notes: str = ""


class BackgroundResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    environment: str | None = None
    dominant_colors: list[Swatch] = Field(default_factory=list)
    palette: list[Swatch] = Field(default_factory=list)
    texture: str = "not determinable"
    complexity: str = "moderate"
    depth: str = "not determinable"
    gradient: str = "not determinable"
    separation: str = "not determinable"
    background_objects: list[str] = Field(default_factory=list)
    negative_space: float = 0.0
    blur: float = 0.0
    edge_density: float = 0.0
    notes: str = ""


class QualityResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    sharpness_score: float = 0.0
    sharpness: str = "not determinable"
    edge_clarity: float = 0.0
    texture_detail: float = 0.0
    noise_level: float = 0.0
    noise: str = "not determinable"
    grain: str = "not determinable"
    compression_artifacts: str = "not significant"
    blockiness: float = 0.0
    dynamic_range: float = 0.0
    motion_blur: str = "not detected"
    depth_blur: str = "not determinable"
    resolution_class: str = "unknown"
    material_realism: str = "not assessed without semantic vision"
    overall: str = "good"
    notes: str = ""


class StyleResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    primary: str = "photographic"
    confidence: float = Field(default=0.4, ge=0.0, le=1.0)
    alternatives: list[str] = Field(default_factory=list)
    cues: list[str] = Field(default_factory=list)
    mood: str | None = None
    genre_notes: str = ""


class SemanticResult(BaseModel):
    """What a sighted reader saw.

    Populated by a configured VLM or by an agent through the review files. It is
    never invented by the deterministic engine.
    """

    model_config = ConfigDict(extra="allow")

    main_subject: str | None = None
    subject_appearance: str | None = None
    subject_pose: str | None = None
    clothing_accessories: str | None = None
    secondary_subjects: list[str] = Field(default_factory=list)
    objects_relationships: str | None = None
    scene_description: str | None = None
    background_objects: list[str] = Field(default_factory=list)
    materials_textures: str | None = None
    photography_style: str | None = None
    light_sources: list[str] = Field(default_factory=list)
    light_direction: str | None = None
    light_quality: str | None = None
    camera_angle: str | None = None
    lens_appearance: str | None = None
    depth_of_field: str | None = None
    color_notes: str | None = None
    text_or_logos: str | None = None
    mood: str | None = None
    subject_box: list[float] | None = None
    uncertainties: list[str] = Field(default_factory=list)
    notes: str | None = None
    source: str = "agent"
    confidence: float = Field(default=0.75, ge=0.0, le=1.0)


class Contradiction(BaseModel):
    model_config = ConfigDict(extra="allow")

    topic: str
    detail: str
    resolution: str
    severity: Literal["low", "medium", "high"] = "low"


class KnowledgeRef(BaseModel):
    model_config = ConfigDict(extra="allow")

    category: str
    title: str
    path: str
    score: float
    snippet: str


class PromptQuality(BaseModel):
    model_config = ConfigDict(extra="allow")

    score: int = Field(default=0, ge=0, le=100)
    passed: bool = False
    issues: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    coverage: dict[str, bool] = Field(default_factory=dict)


class PromptResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    mode: Literal["text", "reference"] = "text"
    universal: str = ""
    negative: str = ""
    extra_features: str | None = None
    sections: dict[str, str] = Field(default_factory=dict)
    quality: PromptQuality = Field(default_factory=PromptQuality)
    adaptations: dict[str, str] = Field(default_factory=dict)


class ProviderResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    requested: bool = False
    status: Literal["not_configured", "ok", "failed", "skipped"] = "skipped"
    provider: str | None = None
    model: str | None = None
    error: str | None = None
    cached: bool = False
    duration_seconds: float | None = None


class Limitations(BaseModel):
    model_config = ConfigDict(extra="allow")

    notes: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="allow")

    schema_version: str = SCHEMA_VERSION
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    source: SourceInfo
    metadata: MetadataResult
    subject: SubjectResult = Field(default_factory=SubjectResult)
    composition: CompositionResult = Field(default_factory=CompositionResult)
    camera: CameraResult = Field(default_factory=CameraResult)
    lighting: LightingResult = Field(default_factory=LightingResult)
    background: BackgroundResult = Field(default_factory=BackgroundResult)
    colors: ColorResult = Field(default_factory=ColorResult)
    quality: QualityResult = Field(default_factory=QualityResult)
    style: StyleResult = Field(default_factory=StyleResult)
    semantic: SemanticResult | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    contradictions: list[Contradiction] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    knowledge: list[KnowledgeRef] = Field(default_factory=list)
    prompt: PromptResult = Field(default_factory=PromptResult)
    provider: ProviderResult = Field(default_factory=ProviderResult)
    limitations: list[str] = Field(default_factory=list)


class Bundle(BaseModel):
    """Internal result: typed analysis plus the loaded pixel data."""

    model_config = ConfigDict(arbitrary_types_allowed=True, extra="allow")

    analysis: AnalysisResult
    reference_png: str | None = None
