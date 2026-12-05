"""Agent semantic-review workflow.

A deterministic engine cannot name a subject, read a material or describe a
scene. Instead of inventing those fields, RIP Image can emit a small review pack:
a numbered task list, an answer template, an overview with a composition grid and
a subject crop. The agent (or a person) fills the answers, then `apply-review`
reruns the analysis with that description and regenerates every export.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .analysis.pipeline import AnalysisRun, analyse_image
from .errors import InputError, OutputExistsError
from .export.writers import ExportResult, export_bundle
from .image_io import crop_normalized
from .models import SemanticResult
from .providers.base import normalize_semantic
from .util import LOG, read_json, write_json

REVIEW_FIELDS: list[dict[str, Any]] = [
    {
        "field": "main_subject",
        "question": "What is the primary subject? Name it precisely in one sentence.",
        "hint": "Example: 'a hand-thrown terracotta vase holding dried eucalyptus'. Avoid identity claims.",
        "required": True,
        "kind": "text",
    },
    {
        "field": "subject_appearance",
        "question": "Describe the subject's visible appearance: age range only if clear, build, hair, surface, material, expression, distinguishing features.",
        "hint": "Describe what is visible. Never name a real person or infer identity.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "subject_pose",
        "question": "Describe the pose, body orientation, gaze, gesture or action.",
        "hint": "For objects: orientation, how it sits, which side faces the camera.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "clothing_accessories",
        "question": "Describe clothing, fabrics, jewellery and worn props. Use null if none.",
        "hint": "Include colour and material where visible.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "secondary_subjects",
        "question": "List secondary people or objects that matter compositionally.",
        "hint": "One item per line or comma-separated.",
        "required": False,
        "kind": "list",
    },
    {
        "field": "objects_relationships",
        "question": "How are objects arranged relative to each other and to the subject?",
        "hint": "Use spatial language: left/right, in front/behind, overlapping, support surface.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "scene_description",
        "question": "Describe the visible environment: indoor/outdoor, surfaces, architecture, weather.",
        "hint": "Only what is visible or strongly implied. Do not invent a location.",
        "required": True,
        "kind": "text",
    },
    {
        "field": "background_objects",
        "question": "List distinct background objects or features.",
        "hint": "One item per line or comma-separated.",
        "required": False,
        "kind": "list",
    },
    {
        "field": "materials_textures",
        "question": "Describe visible materials and surface finishes.",
        "hint": "Skin, fabric weave, metal, glass, wood, stone, food texture, paint, plaster.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "photography_style",
        "question": "What photographic style or genre is this?",
        "hint": "Commercial/product, editorial, portrait, fashion, cinematic still, architectural, landscape, lifestyle, documentary, minimalist, food, still life.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "light_sources",
        "question": "List visible or strongly implied light sources.",
        "hint": "Example: 'large window at camera left', 'bare strobe behind a diffusion panel'.",
        "required": False,
        "kind": "list",
    },
    {
        "field": "light_direction",
        "question": "From where does the key light come, as seen in the frame?",
        "hint": "Direction and height: camera left, above, behind, frontal.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "light_quality",
        "question": "Describe light quality: hard/soft, contrast, fill, rim, colour temperature.",
        "hint": "Example: 'soft warm window light, moderate contrast, gentle fill from the right'.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "camera_angle",
        "question": "What is the apparent camera height and angle?",
        "hint": "Eye level, table level, slightly above, high angle, low angle, straight-on.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "lens_appearance",
        "question": "Describe apparent perspective and lens behaviour. Do not state an exact focal length.",
        "hint": "Wide/normal/telephoto look, compression, distortion, field of view.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "depth_of_field",
        "question": "What is sharp and what is blurred?",
        "hint": "Subject sharp with soft background, deep focus throughout, motion blur.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "color_notes",
        "question": "Describe the palette, dominant hues, grade, saturation and contrast.",
        "hint": "Name colours and the grade: warm earth tones, cool shadows, muted film grade.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "text_or_logos",
        "question": "Transcribe or describe visible text and logos. Use null if none.",
        "hint": "Quote exact wording and note placement.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "mood",
        "question": "What is the mood or tone?",
        "hint": "A short phrase: calm, rustic, contemplative.",
        "required": False,
        "kind": "text",
    },
    {
        "field": "subject_box",
        "question": "Give a normalized subject box [x, y, width, height] in 0..1, or null to use the measured box.",
        "hint": "Use the grid overlay in review/overview_grid.jpg. Example: [0.36, 0.22, 0.33, 0.50].",
        "required": False,
        "kind": "box",
    },
    {
        "field": "uncertainties",
        "question": "List properties the image cannot establish.",
        "hint": "One item per line or comma-separated.",
        "required": False,
        "kind": "list",
    },
    {
        "field": "notes",
        "question": "Anything important not covered above?",
        "hint": "Optional.",
        "required": False,
        "kind": "text",
    },
]

REVIEW_INSTRUCTIONS = (
    "Fill review_answers.json using only what you can see in the reference image. "
    "Leave a field null when the image cannot establish it; do not guess. "
    "The required fields are main_subject and scene_description. "
    "Keep the subject description identity-free. When finished, run: "
    "rip-image apply-review <image> -o <output-dir>"
)


@dataclass
class ReviewPack:
    output_dir: Path
    tasks: Path
    answers: Path
    readme: Path
    overview: Path
    grid: Path
    subject_crop: Path | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "output_dir": str(self.output_dir),
            "tasks": str(self.tasks),
            "answers": str(self.answers),
            "readme": str(self.readme),
            "overview": str(self.overview),
            "grid": str(self.grid),
            "subject_crop": str(self.subject_crop) if self.subject_crop else None,
        }


def _font(size: int) -> ImageFont.ImageFont:
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _grid_image(image: Image.Image) -> Image.Image:
    base = image.copy()
    if base.mode not in ("RGB", "L"):
        base = base.convert("RGB")
    draw = ImageDraw.Draw(base, "RGBA")
    w, h = base.size
    font = _font(max(14, round(min(w, h) * 0.022)))
    line = max(2, round(min(w, h) * 0.0025))
    for index in (1, 2):
        x = round(w * index / 3)
        y = round(h * index / 3)
        draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 180), width=line)
        draw.line([(0, y), (w, y)], fill=(255, 255, 255, 180), width=line)
    # Corner labels give normalized coordinates without hiding the image.
    for fx, fy, label in (
        (0.01, 0.01, "0,0"),
        (0.72, 0.01, "1,0"),
        (0.01, 0.94, "0,1"),
        (0.72, 0.94, "1,1"),
    ):
        x, y = int(w * fx), int(h * fy)
        box = draw.textbbox((x, y), label, font=font)
        draw.rectangle((box[0] - 5, box[1] - 3, box[2] + 5, box[3] + 3), fill=(0, 0, 0, 150))
        draw.text((x, y), label, font=font, fill=(255, 255, 255, 255))
    for index in (1, 2):
        label = f"{index / 3:.2f}"
        x = round(w * index / 3) + 8
        draw.text((x, 10), label, font=font, fill=(255, 255, 255, 255))
        y = round(h * index / 3) + 6
        draw.text((10, y), label, font=font, fill=(255, 255, 255, 255))
    return base


def _answers_template(analysis: Any) -> dict[str, Any]:
    return {
        "_instructions": REVIEW_INSTRUCTIONS,
        "_image": analysis.source.filename,
        "_sha256": analysis.source.sha256,
        "_measured_hints": {
            "subject_box": analysis.subject.primary_box,
            "placement": analysis.subject.placement,
            "area_share": round(analysis.subject.area_share, 4),
            "composition": analysis.composition.framing,
            "key_light": analysis.lighting.key_light_direction,
            "depth_of_field": analysis.camera.depth_of_field,
            "palette": [swatch.hex for swatch in analysis.colors.dominant_colors],
            "style": analysis.style.primary,
        },
        **{task["field"]: None for task in REVIEW_FIELDS},
    }


def create_review_pack(
    run: AnalysisRun,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
) -> ReviewPack:
    """Write the task list, answer template and review images."""

    out = Path(output_dir).expanduser()
    review = out / "review"
    targets = [
        review / "review_tasks.json",
        review / "review_answers.json",
        review / "README.md",
        review / "overview.jpg",
        review / "overview_grid.jpg",
        review / "subject_crop.jpg",
    ]
    if not overwrite:
        existing = [path for path in targets if path.exists()]
        if existing:
            raise OutputExistsError(
                f"review files already exist ({', '.join(path.name for path in existing[:4])}); "
                "pass --overwrite to regenerate the pack"
            )
    review.mkdir(parents=True, exist_ok=True)

    analysis = run.analysis
    tasks_path = write_json(
        review / "review_tasks.json",
        {
            "schema_version": analysis.schema_version,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "image": {
                "filename": analysis.source.filename,
                "sha256": analysis.source.sha256,
                "width": analysis.source.width,
                "height": analysis.source.height,
            },
            "instructions": REVIEW_INSTRUCTIONS,
            "required_fields": [task["field"] for task in REVIEW_FIELDS if task["required"]],
            "tasks": REVIEW_FIELDS,
            "answers_file": "review_answers.json",
            "assets": {
                "overview": "overview.jpg",
                "grid": "overview_grid.jpg",
                "subject_crop": "subject_crop.jpg",
            },
        },
    )
    answers_path = write_json(review / "review_answers.json", _answers_template(analysis))

    overview = run.loaded.thumbnail(1280)
    if overview.mode not in ("RGB", "L"):
        overview = overview.convert("RGB")
    overview_path = review / "overview.jpg"
    overview.save(overview_path, format="JPEG", quality=90, optimize=True)

    grid_path = review / "overview_grid.jpg"
    _grid_image(overview).save(grid_path, format="JPEG", quality=90, optimize=True)

    box = analysis.subject.primary_box or [0.18, 0.18, 0.64, 0.64]
    crop = crop_normalized(run.loaded, box, padding=0.08)
    if crop.mode not in ("RGB", "L"):
        crop = crop.convert("RGB")
    if max(crop.size) > 1200:
        crop.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
    crop_path = review / "subject_crop.jpg"
    crop.save(crop_path, format="JPEG", quality=92, optimize=True)

    readme = review / "README.md"
    readme.write_text(
        "# Semantic review pack\n\n"
        f"Image: `{analysis.source.filename}`\n\n"
        "The deterministic analysis is complete. This pack collects the semantic description that pixels cannot supply.\n\n"
        "1. Open `overview.jpg` and `overview_grid.jpg` (normalized 3×3 grid) plus `subject_crop.jpg`.\n"
        "2. Fill `review_answers.json`. Leave unknown fields `null`; do not guess.\n"
        "3. At minimum, answer `main_subject` and `scene_description`.\n"
        f"4. Run `rip-image apply-review \"{analysis.source.filename}\" -o \"{out}\"`.\n\n"
        "`review_tasks.json` contains the question list, hints and required fields. "
        "Applying answers reruns the analysis with the semantic description and regenerates every export.\n",
        encoding="utf-8",
    )

    LOG.info("review pack written to %s", review)
    return ReviewPack(
        output_dir=out,
        tasks=tasks_path,
        answers=answers_path,
        readme=readme,
        overview=overview_path,
        grid=grid_path,
        subject_crop=crop_path,
    )


def load_answers(path: str | Path) -> tuple[dict[str, Any], SemanticResult]:
    """Load and validate an answer file, returning the raw payload and semantics."""

    answers_path = Path(path).expanduser()
    if not answers_path.is_file():
        raise InputError(f"review answers not found: {answers_path}")
    try:
        raw = read_json(answers_path)
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read review answers: {exc}") from exc
    if not isinstance(raw, dict):
        raise InputError("review answers must be a JSON object")

    if isinstance(raw.get("semantic"), dict):
        payload = dict(raw["semantic"])
    else:
        payload = {key: value for key, value in raw.items() if not str(key).startswith("_")}
    payload = {key: value for key, value in payload.items() if value not in (None, "", [])}
    if not payload.get("main_subject") and not payload.get("scene_description"):
        raise InputError(
            "review answers must include main_subject and/or scene_description; "
            "the template is intentionally blank so nothing is invented"
        )
    try:
        semantic = normalize_semantic(payload, source="agent_review", confidence=0.82)
    except (TypeError, ValueError) as exc:
        raise InputError(f"review answers are not usable: {exc}") from exc
    return raw, semantic


def apply_review(
    image_path: str | Path,
    output_dir: str | Path,
    *,
    answers_path: str | Path | None = None,
    max_side: int = 1600,
    overwrite: bool = True,
    extra_features: str | None = None,
    prompt_mode: str = "text",
) -> tuple[AnalysisRun, ExportResult]:
    """Rerun analysis with review answers and regenerate the export tree."""

    out = Path(output_dir).expanduser()
    answers = Path(answers_path) if answers_path else out / "review" / "review_answers.json"
    _, semantic = load_answers(answers)
    LOG.info("applying semantic review from %s", answers)
    run = analyse_image(
        image_path,
        max_side=max_side,
        semantic=semantic,
        extra_features=extra_features,
        prompt_mode=prompt_mode,
    )
    command = f'rip-image apply-review "{Path(image_path).name}" -o "{out}"'
    result = export_bundle(run, out, overwrite=overwrite, command=command)
    return run, result
