# Knowledge base

REA Image uses a small, transparent photography knowledge base to ground prompt vocabulary and negative terms. Nothing is trained. Retrieval is TF-IDF over Markdown/text chunks, with a curated style playbook.

## Categories

| Category | Built-in document | Used for |
| --- | --- | --- |
| `photography` | portrait analysis, product still life | genre vocabulary and subject handling |
| `lighting` | lighting vocabulary | key/fill/rim, softness, ratio, direction |
| `composition` | composition evidence | thirds, symmetry, balance, negative space |
| `camera` | lens and depth | perspective, focal-length classes, DoF |
| `color_grading` | grade vocabulary | temperature, tint, contrast, tonal style |
| `image_quality` | quality diagnosis | sharpness, noise, compression, blur |
| `prompt_examples` | prompt patterns, reconstruction principles | structure, fidelity, negative phrasing |

The built-in corpus ships inside the package at `rea_image/knowledge/data/`.

## Retrieval

`KnowledgeBase` loads built-in documents first, then a user root. It splits text on blank lines into chunks, tokenises with a small stopword list, computes IDF, and scores queries with cosine similarity over TF-IDF vectors.

Search is deterministic and dependency-free. It is weaker at synonyms than an embedding model, so the documents use consistent photography vocabulary. A query like `soft window light portrait shadow` reliably reaches the lighting and portrait documents.

The prompt engine receives a **style playbook** from `style_playbooks.json`:

```json
{
  "portrait photography": {
    "terms": ["natural skin texture", "catchlights", "..."],
    "lighting": ["..."],
    "pitfalls": ["..."],
    "negative": ["plastic skin", "..."]
  }
}
```

The playbook contributes a few style terms to the opening sentence and a few negative terms. It never overrides measurements.

## Commands

```powershell
rea-image knowledge --stats
rea-image knowledge --search "soft window light portrait"
rea-image knowledge --search "warm grade" --category color_grading --limit 3
rea-image knowledge --ingest notes.pdf --category lighting
rea-image knowledge --ingest notes.md --category composition
rea-image knowledge --index
rea-image knowledge --user-dir ./my-knowledge --stats
```

`--stats` shows roots, document count, chunk count and category counts.

`--search` returns category, title, path, score and a 280-character snippet. `--format json` returns the same as structured objects.

`--ingest` extracts text, refuses sources with fewer than 80 usable characters, and writes a Markdown file under `<user-root>/<category>/<stem>.md` with a provenance note. The original file is not modified.

`--index` writes `<user-root>/.index/index.json` with every chunk. It is a debugging and inspection aid; retrieval does not require it.

## User root

Resolution order:

1. `--user-dir` on the command.
2. `REA_IMAGE_KNOWLEDGE_DIR`.
3. `./knowledge` in the current working directory.

The user root is optional. A missing directory is ignored. User documents are merged with built-ins; duplicate paths are skipped.

## PDF ingestion

PDF support uses PyMuPDF:

```powershell
python -m pip install "rea-image[knowledge]"
```

Each page is extracted with `page.get_text("text")` and joined with blank lines. Scanned PDFs without a text layer produce no usable text and are rejected. OCR is deliberately out of scope.

## Adding a built-in document

Create a Markdown file under the matching category:

```text
rea_image/knowledge/data/lighting/my-notes.md
```

Start with a single `# Title`. The loader uses that as the document title and the folder name as the category. No registration is required.

## Design constraints

- No model training, fine-tuning or embeddings.
- No network access for retrieval.
- No hidden corpus.
- No automatic ingestion of arbitrary folders.
- Imported text is marked with a provenance note and should be verified before relying on it.
- Knowledge only influences vocabulary and negative terms. It never changes measured values, evidence categories or contradictions.
