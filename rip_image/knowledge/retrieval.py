"""Searchable photography knowledge with a dependency-free TF-IDF retriever.

Built-in documents ship inside the package. A user knowledge directory can add
Markdown, text and (with PyMuPDF installed) PDF sources; nothing is trained.
"""

from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from ..models import KnowledgeRef
from ..util import LOG

BUILTIN_ROOT = Path(__file__).resolve().parent / "data"
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "then", "than", "that", "this", "these", "those",
    "is", "are", "was", "were", "be", "been", "being", "to", "of", "in", "on", "at", "for", "with",
    "by", "from", "as", "it", "its", "into", "over", "under", "about", "after", "before", "not",
    "no", "can", "may", "will", "would", "should", "could", "do", "does", "did", "has", "have",
    "had", "you", "your", "we", "our", "they", "their", "he", "she", "his", "her", "i", "me",
}


def default_user_root() -> Path:
    raw = os.getenv("RIP_IMAGE_KNOWLEDGE_DIR", "").strip()
    if raw:
        return Path(raw).expanduser()
    local = Path.cwd() / "knowledge"
    return local


def tokenize(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 1 and w not in STOPWORDS]


@dataclass
class Chunk:
    category: str
    title: str
    path: str
    text: str
    tokens: list[str] = field(default_factory=list)


@dataclass
class Document:
    path: Path
    category: str
    title: str
    text: str


class KnowledgeBase:
    def __init__(self, user_root: Path | None = None, *, builtin_root: Path | None = None):
        self.user_root = Path(user_root) if user_root else default_user_root()
        self.builtin_root = Path(builtin_root) if builtin_root else BUILTIN_ROOT
        self._docs: list[Document] | None = None
        self._chunks: list[Chunk] | None = None
        self._idf: dict[str, float] | None = None

    def documents(self) -> list[Document]:
        if self._docs is not None:
            return self._docs
        docs: list[Document] = []
        seen: set[Path] = set()
        for root in (self.builtin_root, self.user_root):
            if not root or not root.is_dir():
                continue
            for path in sorted(root.rglob("*")):
                if not path.is_file() or path.suffix.lower() not in (".md", ".txt"):
                    continue
                resolved = path.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                try:
                    text = path.read_text(encoding="utf-8", errors="replace").strip()
                except OSError as exc:
                    LOG.debug("knowledge file unreadable: %s (%s)", path, exc)
                    continue
                if not text:
                    continue
                try:
                    rel = path.relative_to(root)
                except ValueError:
                    rel = Path(path.name)
                category = rel.parts[0] if len(rel.parts) > 1 else "general"
                title = _title_from(text, path)
                docs.append(Document(path=path, category=category, title=title, text=text))
        self._docs = docs
        return docs

    def chunks(self) -> list[Chunk]:
        if self._chunks is not None:
            return self._chunks
        chunks: list[Chunk] = []
        for doc in self.documents():
            try:
                rel = doc.path.relative_to(self.builtin_root)
            except ValueError:
                rel = doc.path
            for part in _split_chunks(doc.text):
                if len(part) < 40:
                    continue
                chunks.append(
                    Chunk(
                        category=doc.category,
                        title=doc.title,
                        path=rel.as_posix(),
                        text=part,
                        tokens=tokenize(doc.title + " " + part),
                    )
                )
        self._chunks = chunks
        self._idf = _compute_idf([c.tokens for c in chunks])
        return chunks

    def search(self, query: str, *, limit: int = 5, category: str | None = None) -> list[KnowledgeRef]:
        chunks = self.chunks()
        if not chunks or not query.strip() or limit <= 0:
            return []
        idf = self._idf or {}
        query_tokens = tokenize(query)
        if not query_tokens:
            return []
        q_tf = Counter(query_tokens)
        q_vec = {k: (1 + math.log(v)) * idf.get(k, 0.0) for k, v in q_tf.items()}
        q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
        scored: list[tuple[float, Chunk]] = []
        for chunk in chunks:
            if category and chunk.category != category:
                continue
            tf = Counter(chunk.tokens)
            dot = 0.0
            for token, q_weight in q_vec.items():
                if token in tf:
                    dot += q_weight * (1 + math.log(tf[token])) * idf.get(token, 0.0)
            if dot <= 0:
                continue
            norm = math.sqrt(sum(((1 + math.log(v)) * idf.get(k, 0.0)) ** 2 for k, v in tf.items())) or 1.0
            score = dot / (q_norm * norm)
            scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        out: list[KnowledgeRef] = []
        seen: set[tuple[str, str]] = set()
        for score, chunk in scored:
            key = (chunk.path, chunk.title)
            if key in seen:
                continue
            seen.add(key)
            snippet = re.sub(r"\s+", " ", chunk.text)[:280].strip()
            out.append(
                KnowledgeRef(
                    category=chunk.category,
                    title=chunk.title,
                    path=chunk.path,
                    score=round(float(score), 4),
                    snippet=snippet,
                )
            )
            if len(out) >= limit:
                break
        return out

    def references_for(self, style: str, semantic_text: str = "", *, limit: int = 4) -> list[KnowledgeRef]:
        query = " ".join([style, semantic_text, "composition lighting lens colour material prompt fidelity"])
        return self.search(query, limit=limit)

    def playbook(self, style: str) -> dict[str, Any]:
        path = self.builtin_root / "style_playbooks.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        default = data.get("default", {})
        matched = data.get(style, {})
        if not matched:
            low = style.lower()
            for key, value in data.items():
                if key != "default" and (key.lower() in low or low in key.lower()):
                    matched = value
                    break
        merged = {key: list(default.get(key, [])) + list(matched.get(key, [])) for key in {"terms", "lighting", "pitfalls", "negative"}}
        return merged

    def stats(self) -> dict[str, Any]:
        docs = self.documents()
        chunks = self.chunks()
        categories = Counter(doc.category for doc in docs)
        return {
            "builtin_root": str(self.builtin_root),
            "user_root": str(self.user_root),
            "documents": len(docs),
            "chunks": len(chunks),
            "categories": dict(sorted(categories.items())),
            "files": [str(doc.path) for doc in docs],
        }


def _title_from(text: str, path: Path) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()[:120]
    return path.stem.replace("-", " ").replace("_", " ").title()


def _split_chunks(text: str, *, max_len: int = 900) -> list[str]:
    parts = re.split(r"\n\s*\n", text)
    chunks: list[str] = []
    current = ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(current) + len(part) + 2 <= max_len:
            current = f"{current}\n\n{part}".strip()
        else:
            if current:
                chunks.append(current)
            current = part
    if current:
        chunks.append(current)
    return chunks


def _compute_idf(token_lists: list[list[str]]) -> dict[str, float]:
    n = max(1, len(token_lists))
    df: Counter = Counter()
    for tokens in token_lists:
        df.update(set(tokens))
    return {term: math.log((n + 1) / (count + 1)) + 1.0 for term, count in df.items()}


def iter_source_files(path: Path) -> Iterable[Path]:
    path = Path(path)
    if path.is_file() and path.suffix.lower() in (".pdf", ".md", ".txt"):
        yield path
    elif path.is_dir():
        for child in sorted(path.rglob("*")):
            if child.is_file() and child.suffix.lower() in (".pdf", ".md", ".txt"):
                yield child


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".md", ".txt"):
        return path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".pdf":
        try:
            import fitz  # type: ignore
        except ImportError as exc:
            raise RuntimeError("PDF ingestion requires PyMuPDF: pip install 'rip-image[knowledge]'") from exc
        try:
            doc = fitz.open(str(path))
            pages = []
            for page in doc:
                pages.append(page.get_text("text"))
            doc.close()
            return "\n\n".join(pages)
        except Exception as exc:  # noqa: BLE001 - fitz raises several document errors
            raise RuntimeError(f"could not read PDF {path.name}: {exc}") from exc
    raise ValueError(f"unsupported knowledge source: {path.suffix}")


def ingest_file(source: Path, user_root: Path, category: str) -> Path:
    source = Path(source)
    category = re.sub(r"[^A-Za-z0-9_-]+", "-", category.strip()).strip("-") or "general"
    text = extract_text(source).strip()
    if len(text) < 80:
        raise ValueError(f"no usable text extracted from {source.name}")
    target = Path(user_root) / category / f"{source.stem}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    header = f"# {source.stem.replace('-', ' ').replace('_', ' ').title()}\n\n"
    note = f"> Imported from `{source.name}`. Text extracted for retrieval; verify before relying on it.\n\n"
    target.write_text(header + note + text + "\n", encoding="utf-8")
    return target


def write_index(user_root: Path | None = None) -> Path:
    kb = KnowledgeBase(user_root)
    chunks = kb.chunks()
    path = (Path(user_root) if user_root else default_user_root()) / ".index" / "index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "builtin_root": str(kb.builtin_root),
        "user_root": str(kb.user_root),
        "chunks": [
            {"category": c.category, "title": c.title, "path": c.path, "text": c.text}
            for c in chunks
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path
