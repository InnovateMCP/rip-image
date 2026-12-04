from __future__ import annotations

import json

import pytest

from rea_image.errors import OutputExistsError
from rea_image.export.writers import export_bundle, export_prompts

REQUIRED = [
    "IMAGE.md",
    "image_prompt.txt",
    "negative_prompt.txt",
    "analysis.json",
    "report.html",
    "evidence/metadata.json",
    "evidence/colors.json",
    "evidence/composition.json",
    "evidence/lighting.json",
    "evidence/quality.json",
    "assets/reference.png",
]


def test_required_output_tree(analysed, tmp_path):
    result = export_bundle(analysed, tmp_path / "out")
    for relative in REQUIRED:
        path = tmp_path / "out" / relative
        assert path.is_file(), relative
        assert path.stat().st_size > 0
    assert result.prompt_txt.name == "image_prompt.txt"
    assert result.report.name == "report.html"


def test_analysis_json_is_parseable_and_redacted(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out")
    data = json.loads((tmp_path / "out" / "analysis.json").read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0"
    assert data["source"]["path"] is None
    assert data["prompt"]["universal"].startswith("A ")
    assert data["evidence"]
    assert data["prompt"]["quality"]["score"] >= 75
    assert data["export"]["generator"] == "rea-image"


def test_prompt_files_are_plain_text(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out")
    prompt = (tmp_path / "out" / "image_prompt.txt").read_text(encoding="utf-8")
    negative = (tmp_path / "out" / "negative_prompt.txt").read_text(encoding="utf-8")
    assert prompt.endswith("\n")
    assert negative.endswith("\n")
    assert "--ar" not in prompt
    assert prompt == analysed.analysis.prompt.universal.rstrip() + "\n"


def test_evidence_files_match_ledger(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out")
    metadata = json.loads((tmp_path / "out" / "evidence" / "metadata.json").read_text(encoding="utf-8"))
    assert metadata["module"] == "metadata"
    assert metadata["count"] == len(metadata["evidence"])
    assert metadata["source"]["sha256"] == analysed.analysis.source.sha256
    index = json.loads((tmp_path / "out" / "evidence" / "index.json").read_text(encoding="utf-8"))
    assert index["total"] == len(analysed.analysis.evidence)
    assert index["modules"]["metadata"]["required"] is True
    assert index["modules"]["camera"]["required"] is False


def test_report_is_self_contained(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out")
    html = (tmp_path / "out" / "report.html").read_text(encoding="utf-8")
    assert html.startswith("<!doctype html>")
    assert "data:image/jpeg;base64," in html
    assert "http://" not in html
    assert "https://" not in html
    assert "Observed" in html or "observed" in html
    assert "terracotta" in html
    assert "<script" not in html.lower()


def test_markdown_dossier_sections(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out", command="rea-image analyse image.png -o out")
    text = (tmp_path / "out" / "IMAGE.md").read_text(encoding="utf-8")
    for heading in (
        "# still_life.png",
        "## Reconstruction prompt",
        "## Subject and scene",
        "## Composition",
        "## Camera and perspective",
        "## Lighting",
        "## Colour",
        "## Background",
        "## Image quality",
        "## Evidence ledger",
        "## Uncertainties",
        "## Limitations",
        "## Reproduction",
    ):
        assert heading in text
    assert "rea-image analyse" in text
    assert "terracotta" in text


def test_overwrite_protection(analysed, tmp_path):
    export_bundle(analysed, tmp_path / "out")
    with pytest.raises(OutputExistsError):
        export_bundle(analysed, tmp_path / "out")
    result = export_bundle(analysed, tmp_path / "out", overwrite=True)
    assert result.report.is_file()


def test_prompt_only_export(analysed, tmp_path):
    result = export_prompts(analysed, tmp_path / "prompts")
    assert result.prompt_txt.is_file()
    assert result.negative_txt.is_file()
    assert not (tmp_path / "prompts" / "analysis.json").exists()
    with pytest.raises(OutputExistsError):
        export_prompts(analysed, tmp_path / "prompts")
