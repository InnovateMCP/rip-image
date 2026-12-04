from __future__ import annotations

import json

import pytest

from rea_image.errors import InputError
from rea_image.review import apply_review, create_review_pack, load_answers


def test_review_pack_files(analysed, tmp_path):
    pack = create_review_pack(analysed, tmp_path / "out")
    assert pack.tasks.is_file()
    assert pack.answers.is_file()
    assert pack.overview.is_file()
    assert pack.grid.is_file()
    assert pack.subject_crop is not None and pack.subject_crop.is_file()
    tasks = json.loads(pack.tasks.read_text(encoding="utf-8"))
    assert tasks["required_fields"] == ["main_subject", "scene_description"]
    assert len(tasks["tasks"]) >= 18
    answers = json.loads(pack.answers.read_text(encoding="utf-8"))
    assert answers["main_subject"] is None
    assert answers["_measured_hints"]["style"]


def test_apply_review_reruns_and_rewrites(analysed, sample_image, tmp_path):
    out = tmp_path / "out"
    create_review_pack(analysed, out)
    answers = out / "review" / "review_answers.json"
    data = json.loads(answers.read_text(encoding="utf-8"))
    data["main_subject"] = "a terracotta vase with dried stems and two pieces of fruit"
    data["scene_description"] = "a quiet interior still life on a wooden table beside a window"
    data["materials_textures"] = "matte clay, waxy fruit skin and coarse wood"
    answers.write_text(json.dumps(data), encoding="utf-8")

    run, result = apply_review(sample_image, out, answers_path=answers, overwrite=True)
    assert run.analysis.semantic is not None
    assert "terracotta vase" in run.analysis.semantic.main_subject
    assert "terracotta vase" in run.analysis.prompt.universal
    assert result.prompt_txt.is_file()
    assert result.report.is_file()
    assert (out / "IMAGE.md").is_file()


def test_blank_answers_are_rejected(analysed, tmp_path):
    pack = create_review_pack(analysed, tmp_path / "out")
    with pytest.raises(InputError):
        load_answers(pack.answers)


def test_missing_answers_are_rejected(tmp_path):
    with pytest.raises(InputError):
        load_answers(tmp_path / "missing.json")
