"""Output writers for the required RIP Image artefact tree."""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..analysis.pipeline import AnalysisRun
from ..errors import OutputExistsError
from ..image_io import save_reference
from ..models import AnalysisResult, EvidenceCategory
from ..util import LOG, write_json
from .html import render_html
from .markdown import render_markdown

MODULE_FILES = {
    "metadata": "metadata.json",
    "subject": "subject.json",
    "composition": "composition.json",
    "colors": "colors.json",
    "lighting": "lighting.json",
    "camera": "camera.json",
    "background": "background.json",
    "quality": "quality.json",
    "style": "style.json",
    "semantic": "semantic.json",
}

REQUIRED_EVIDENCE = ("metadata", "colors", "composition", "lighting", "quality")

OUTPUT_FILES = (
    "IMAGE.md",
    "image_prompt.txt",
    "negative_prompt.txt",
    "analysis.json",
    "report.html",
    "assets/reference.png",
    "evidence/index.json",
) + tuple(f"evidence/{name}" for name in MODULE_FILES.values())


@dataclass
class ExportResult:
    output_dir: Path
    files: list[Path] = field(default_factory=list)
    analysis_json: Path | None = None
    prompt_txt: Path | None = None
    negative_txt: Path | None = None
    markdown: Path | None = None
    report: Path | None = None
    reference: Path | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "output_dir": str(self.output_dir),
            "files": [str(path) for path in self.files],
            "analysis_json": str(self.analysis_json) if self.analysis_json else None,
            "prompt_txt": str(self.prompt_txt) if self.prompt_txt else None,
            "negative_txt": str(self.negative_txt) if self.negative_txt else None,
            "markdown": str(self.markdown) if self.markdown else None,
            "report": str(self.report) if self.report else None,
            "reference": str(self.reference) if self.reference else None,
        }


def analysis_dict(analysis: AnalysisResult, *, redact_path: bool = True) -> dict[str, Any]:
    data = analysis.model_dump(mode="json")
    if redact_path and isinstance(data.get("source"), dict):
        data["source"]["path"] = None
    data["export"] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": "rip-image",
        "schema_version": analysis.schema_version,
    }
    return data


def _evidence_payload(analysis: AnalysisResult, module: str) -> dict[str, Any]:
    items = [item.model_dump(mode="json") for item in analysis.evidence if (item.module or "other") == module]
    return {
        "module": module,
        "source": {
            "filename": analysis.source.filename,
            "sha256": analysis.source.sha256,
            "width": analysis.source.width,
            "height": analysis.source.height,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(items),
        "categories": {
            category.value: sum(1 for item in items if item["category"] == category.value)
            for category in EvidenceCategory
        },
        "evidence": items,
    }


def _check_overwrite(targets: list[Path], *, overwrite: bool) -> None:
    if overwrite:
        return
    existing = [path for path in targets if path.exists()]
    if existing:
        listing = ", ".join(path.name for path in existing[:6])
        more = f" and {len(existing) - 6} more" if len(existing) > 6 else ""
        raise OutputExistsError(
            f"refusing to overwrite existing output ({listing}{more}); pass --overwrite to replace it"
        )


def export_bundle(
    run: AnalysisRun,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
    command: str | None = None,
    reference_asset: bool = True,
) -> ExportResult:
    """Write the complete required artefact tree and return every path."""

    out = Path(output_dir).expanduser()
    targets = [out / relative for relative in OUTPUT_FILES]
    if not reference_asset:
        targets = [path for path in targets if path.name != "reference.png"]
    _check_overwrite(targets, overwrite=overwrite)

    out.mkdir(parents=True, exist_ok=True)
    (out / "evidence").mkdir(exist_ok=True)
    (out / "assets").mkdir(exist_ok=True)

    analysis = run.analysis
    result = ExportResult(output_dir=out)

    LOG.info("writing analysis.json")
    result.analysis_json = write_json(out / "analysis.json", analysis_dict(analysis))

    LOG.info("writing evidence files")
    index: dict[str, Any] = {
        "source": analysis.source.filename,
        "sha256": analysis.source.sha256,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "modules": {},
    }
    for module, filename in MODULE_FILES.items():
        payload = _evidence_payload(analysis, module)
        path = write_json(out / "evidence" / filename, payload)
        result.files.append(path)
        index["modules"][module] = {
            "file": f"evidence/{filename}",
            "count": payload["count"],
            "required": module in REQUIRED_EVIDENCE,
        }
    index["total"] = len(analysis.evidence)
    write_json(out / "evidence" / "index.json", index)

    LOG.info("writing prompts")
    result.prompt_txt = out / "image_prompt.txt"
    result.prompt_txt.write_text(analysis.prompt.universal.rstrip() + "\n", encoding="utf-8")
    result.negative_txt = out / "negative_prompt.txt"
    result.negative_txt.write_text(analysis.prompt.negative.rstrip() + "\n", encoding="utf-8")

    LOG.info("writing IMAGE.md")
    result.markdown = out / "IMAGE.md"
    result.markdown.write_text(render_markdown(analysis, command=command), encoding="utf-8")

    LOG.info("writing report.html")
    result.report = out / "report.html"
    result.report.write_text(render_html(analysis, run.loaded), encoding="utf-8")

    if reference_asset:
        LOG.info("writing reference asset")
        result.reference = save_reference(run.loaded, out / "assets" / "reference.png")

    result.files = [
        result.analysis_json,
        *result.files,
        result.prompt_txt,
        result.negative_txt,
        result.markdown,
        result.report,
        *( [result.reference] if result.reference else [] ),
        out / "evidence" / "index.json",
    ]
    result.files = [path for path in dict.fromkeys(result.files) if path is not None]
    LOG.info("exported %d files to %s", len(result.files), out)
    return result


def export_prompts(
    run: AnalysisRun,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
) -> ExportResult:
    """Write only the two prompt text files."""

    out = Path(output_dir).expanduser()
    targets = [out / "image_prompt.txt", out / "negative_prompt.txt"]
    _check_overwrite(targets, overwrite=overwrite)
    out.mkdir(parents=True, exist_ok=True)
    analysis = run.analysis
    result = ExportResult(output_dir=out)
    result.prompt_txt = out / "image_prompt.txt"
    result.prompt_txt.write_text(analysis.prompt.universal.rstrip() + "\n", encoding="utf-8")
    result.negative_txt = out / "negative_prompt.txt"
    result.negative_txt.write_text(analysis.prompt.negative.rstrip() + "\n", encoding="utf-8")
    result.files = [result.prompt_txt, result.negative_txt]
    return result


def copy_asset(source: str | Path, destination: str | Path) -> Path:
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, destination)
    return destination
