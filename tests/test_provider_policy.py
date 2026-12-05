"""Provider opt-in policy: credentials alone must never trigger a network call."""

from __future__ import annotations

import pytest

from rea_image.analysis.pipeline import _provider_requested, analyse_image

PROVIDER_KEYS = (
    "REA_IMAGE_VLM",
    "REA_IMAGE_VLM_PROVIDER",
    "REA_IMAGE_VLM_BASE_URL",
    "REA_IMAGE_VLM_API_KEY",
    "REA_IMAGE_VLM_MODEL",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
)


@pytest.fixture()
def clean_provider_env(monkeypatch):
    for key in PROVIDER_KEYS:
        monkeypatch.delenv(key, raising=False)
    return monkeypatch


def test_provider_is_off_when_unset(clean_provider_env):
    assert _provider_requested() is False


def test_provider_switch_values(clean_provider_env):
    for value in ("on", "true", "1", "yes"):
        clean_provider_env.setenv("REA_IMAGE_VLM", value)
        assert _provider_requested() is True
    clean_provider_env.setenv("REA_IMAGE_VLM", "auto")
    assert _provider_requested() is None
    clean_provider_env.setenv("REA_IMAGE_VLM", "off")
    assert _provider_requested() is False
    clean_provider_env.setenv("REA_IMAGE_VLM", "nonsense")
    assert _provider_requested() is False


def test_incomplete_provider_is_reported_not_fatal(clean_provider_env, sample_image):
    clean_provider_env.setenv("REA_IMAGE_VLM", "on")
    clean_provider_env.setenv("REA_IMAGE_VLM_PROVIDER", "openai")
    run = analyse_image(sample_image, use_provider=None)
    assert run.analysis.provider.requested is True
    assert run.analysis.provider.status == "not_configured"
    assert run.analysis.provider.error
    assert run.analysis.prompt.universal


def test_parse_json_response_strips_think_block():
    from rea_image.providers.base import normalize_semantic, parse_json_response

    raw = '<think>Considering {"draft": true} here</think>\n```json\n{"main_subject": "ceramic mug"}\n```'
    parsed = parse_json_response(raw)
    assert parsed == {"main_subject": "ceramic mug"}

    prefill = 'reasoning {"draft": 1}</think>{"main_subject": "tea cup"}'
    assert parse_json_response(prefill) == {"main_subject": "tea cup"}

    sem = normalize_semantic({"main_subject": "mug", "scene_description": "wood table", "background": None})
    assert sem.scene_description == "wood table"
