from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for key in (
        "RIP_IMAGE_VLM_PROVIDER",
        "RIP_IMAGE_VLM_BASE_URL",
        "RIP_IMAGE_VLM_API_KEY",
        "RIP_IMAGE_VLM_MODEL",
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
    ):
        env.pop(key, None)
    return subprocess.run(
        [sys.executable, "-m", "rip_image.cli", *args],
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=240,
    )


def test_version_and_help():
    version = run_cli("--version")
    assert version.returncode == 0
    assert "rip-image 0.1.0" in version.stdout
    help_result = run_cli("--help")
    assert help_result.returncode == 0
    for command in ("analyse", "prompt", "export", "review", "apply-review", "knowledge", "mcp"):
        assert command in help_result.stdout


def test_analyse_text(sample_image):
    proc = run_cli("analyse", sample_image, "--no-vlm", "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert "Reconstruction prompt" in proc.stdout
    assert "Prompt      " in proc.stdout
    assert "evidence" in proc.stdout.lower()


def test_analyse_json_is_clean(sample_image):
    proc = run_cli("analyse", sample_image, "--no-vlm", "--format", "json", "--quiet")
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data["schema_version"] == "1.0"
    assert data["source"]["filename"] == "still_life.png"
    assert data["prompt"]["quality"]["score"] >= 70
    assert data["evidence"]


def test_analyse_with_output(sample_image, tmp_path):
    out = tmp_path / "out"
    proc = run_cli("analyse", sample_image, "-o", str(out), "--no-vlm", "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert (out / "image_prompt.txt").is_file()
    assert (out / "report.html").is_file()
    assert (out / "evidence" / "metadata.json").is_file()


def test_prompt_command(sample_image):
    proc = run_cli("prompt", sample_image, "--no-vlm", "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.startswith(("A ", "An "))
    assert "single photographic image" in proc.stdout.lower()
    assert "reference image" not in proc.stdout.lower()
    ref = run_cli("prompt", sample_image, "--no-vlm", "--quiet", "--mode", "reference")
    assert "reference image" in ref.stdout.lower()
    negative = run_cli("prompt", sample_image, "--negative", "--no-vlm", "--quiet")
    assert "different subject" in negative.stdout
    adapted = run_cli("prompt", sample_image, "--adapt", "midjourney", "--no-vlm", "--quiet")
    assert "--ar 3:4" in adapted.stdout


def test_export_txt(sample_image, tmp_path):
    out = tmp_path / "exported"
    proc = run_cli("export", sample_image, "--format", "txt", "-o", str(out), "--no-vlm", "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert Path(proc.stdout.strip()).is_file()
    assert (out / "analysis.json").is_file()


def test_export_overwrite_protection(sample_image, tmp_path):
    out = tmp_path / "exported"
    first = run_cli("export", sample_image, "-o", str(out), "--no-vlm", "--quiet")
    assert first.returncode == 0
    second = run_cli("export", sample_image, "-o", str(out), "--no-vlm", "--quiet")
    assert second.returncode == 5
    assert "overwrite" in second.stderr.lower()
    third = run_cli("export", sample_image, "-o", str(out), "--overwrite", "--no-vlm", "--quiet")
    assert third.returncode == 0


def test_invalid_input_exit_code(tmp_path):
    proc = run_cli("analyse", str(tmp_path / "missing.png"), "--no-vlm", "--quiet")
    assert proc.returncode == 2
    assert "not found" in proc.stderr.lower()


def test_json_error_envelope(tmp_path):
    proc = run_cli("analyse", str(tmp_path / "missing.png"), "--format", "json", "--no-vlm", "--quiet")
    assert proc.returncode == 2
    data = json.loads(proc.stdout)
    assert data["ok"] is False
    assert data["code"] == "input_error"


def test_knowledge_stats():
    proc = run_cli("knowledge", "--stats", "--quiet")
    assert proc.returncode == 0, proc.stderr
    assert "photography" in proc.stdout
    assert "lighting" in proc.stdout
    assert "prompt_examples" in proc.stdout


def test_review_and_apply_cli(sample_image, tmp_path):
    out = tmp_path / "review-out"
    review = run_cli("review", sample_image, "-o", str(out), "--no-vlm", "--quiet")
    assert review.returncode == 0, review.stderr
    answers_path = out / "review" / "review_answers.json"
    data = json.loads(answers_path.read_text(encoding="utf-8"))
    data["main_subject"] = "a terracotta vase with dried stems and fruit"
    data["scene_description"] = "a quiet still life on a wooden table"
    answers_path.write_text(json.dumps(data), encoding="utf-8")
    applied = run_cli("apply-review", sample_image, "-o", str(out), "--quiet")
    assert applied.returncode == 0, applied.stderr
    assert "terracotta vase" in (out / "image_prompt.txt").read_text(encoding="utf-8")


def test_prompt_extra_flag_and_ask_extra(sample_image):
    direct = run_cli("prompt", sample_image, "--no-vlm", "--quiet", "--extra", "soft lens flare")
    assert direct.returncode == 0, direct.stderr
    assert "soft lens flare" in direct.stdout

    proc = subprocess.run(
        [sys.executable, "-m", "rip_image.cli", "prompt", sample_image, "--no-vlm", "--quiet", "--ask-extra"],
        cwd=str(ROOT),
        input="y\ndramatic twilight sky\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=240,
    )
    assert proc.returncode == 0, proc.stderr
    assert "Would you like to add extra features in the image?" in proc.stdout
    assert "dramatic twilight sky" in proc.stdout
