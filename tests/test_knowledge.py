from __future__ import annotations

import json

import pytest

from rip_image.knowledge.retrieval import KnowledgeBase, ingest_file, write_index

REQUIRED_CATEGORIES = {
    "photography",
    "lighting",
    "composition",
    "camera",
    "color_grading",
    "image_quality",
    "prompt_examples",
}


def test_builtin_knowledge_categories_and_search():
    kb = KnowledgeBase(user_root=None)
    stats = kb.stats()
    assert stats["documents"] >= 8
    assert stats["chunks"] >= 8
    assert REQUIRED_CATEGORIES <= set(stats["categories"])
    refs = kb.search("soft window light portrait shadow", limit=4)
    assert refs
    assert all(0.0 < ref.score <= 1.0 for ref in refs)
    assert all(ref.snippet for ref in refs)


def test_playbooks_are_available():
    kb = KnowledgeBase(user_root=None)
    playbook = kb.playbook("portrait photography")
    assert "terms" in playbook
    assert "negative" in playbook
    assert playbook["terms"]


def test_ingest_text_source(tmp_path):
    source = tmp_path / "lighting-notes.md"
    source.write_text(
        "# Lighting notes\n\n"
        "A large diffused window at camera left creates a soft key with a gentle falloff. "
        "A white bounce card on the right keeps the shadow side open without flattening the face. "
        "Keep the background one stop darker to preserve separation.\n",
        encoding="utf-8",
    )
    user_root = tmp_path / "knowledge"
    target = ingest_file(source, user_root, "lighting")
    assert target.is_file()
    assert target.parent.name == "lighting"
    assert "diffused window" in target.read_text(encoding="utf-8")
    kb = KnowledgeBase(user_root=user_root)
    refs = kb.search("diffused window bounce card", limit=3)
    assert refs
    assert any(ref.category == "lighting" for ref in refs)


def test_ingest_pdf_source(tmp_path):
    fitz = pytest.importorskip("fitz")
    source = tmp_path / "colour-notes.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Colour grading notes. Warm highlights and slightly cool shadows create a split tone. "
        "Keep saturation restrained and protect skin tones. Avoid an HDR look.",
        fontsize=11,
    )
    doc.save(source)
    doc.close()
    target = ingest_file(source, tmp_path / "knowledge", "color_grading")
    assert target.is_file()
    assert "split tone" in target.read_text(encoding="utf-8")


def test_write_index(tmp_path):
    path = write_index(tmp_path / "knowledge")
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["chunks"]
    assert "builtin_root" in data


def test_search_zero_limit_returns_empty():
    kb = KnowledgeBase(user_root=None)
    assert kb.search("soft window light", limit=0) == []
