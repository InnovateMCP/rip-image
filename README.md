# REA Image

Evidence-based reverse engineering for still images. REA Image measures what a photograph actually contains, separates **observed** facts from **inferred** readings and **uncertain** questions, then writes a model-independent reconstruction prompt and a complete dossier an agent or a person can audit.

It is not an image generator, a captioner, a face recogniser, or a promise that a prompt can recover the original scene. The reference image remains the authority for identity and anything outside the frame.

## What you get

```text
out/
├── IMAGE.md                 # agent-readable dossier
├── image_prompt.txt         # universal reconstruction prompt
├── negative_prompt.txt      # tailored negative prompt
├── analysis.json            # full typed result and evidence ledger
├── report.html              # self-contained visual report (preview embedded)
├── evidence/
│   ├── metadata.json
│   ├── colors.json
│   ├── composition.json
│   ├── lighting.json
│   ├── quality.json
│   ├── subject.json
│   ├── camera.json
│   ├── background.json
│   ├── style.json
│   ├── semantic.json
│   └── index.json
└── assets/
    └── reference.png        # full-resolution oriented reference
```

## Quick start

Requires Python 3.10+ (tested on 3.11).

```powershell
cd D:\rea-image
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Analyse an image and print a summary plus the prompt:

```powershell
rea-image analyse image.png
```

Write the full artefact tree:

```powershell
rea-image analyse image.png -o out
```

Generate only the prompt:

```powershell
rea-image prompt image.png
rea-image prompt image.png --negative
rea-image prompt image.png --adapt midjourney
```

Export and inspect JSON:

```powershell
rea-image export image.png --format txt -o out
rea-image analyse image.png --format json -o out
```

If the console script is not on `PATH`, use `.\.venv\Scripts\rea-image.exe`.

## The evidence rule

Every claim carries a category, a confidence and a source:

| Category | Meaning | Example |
| --- | --- | --- |
| **Observed** | Measured from pixels, EXIF or directly visible | `1200 × 1600 px`, `3:4`, dominant palette share |
| **Inferred** | A reading supported by evidence | `soft directional light from camera left`, `very shallow depth of field` |
| **Uncertain** | The image cannot settle it | exact lens model, subject identity, off-frame context |

Estimates are phrased as estimates. Contradictions are recorded with a resolution rather than silently averaged. GPS coordinates are never emitted; only their presence is noted.

## Commands

| Command | Purpose |
| --- | --- |
| `rea-image analyse IMAGE [-o DIR] [--format text\|json\|markdown]` | Measure, score, generate the prompt, optionally export |
| `rea-image prompt IMAGE [--negative] [--adapt midjourney\|stable_diffusion\|flux_dalle_gemini\|concise]` | Print the universal prompt or an adaptation |
| `rea-image export IMAGE [--format txt\|json\|markdown\|html] [-o DIR]` | Write the complete tree |
| `rea-image review IMAGE -o DIR` | Create a semantic review pack (tasks, grid, crop, blank answers) |
| `rea-image apply-review IMAGE -o DIR [--answers FILE]` | Apply answers, rerun analysis, regenerate exports |
| `rea-image knowledge [--stats\|--search QUERY\|--ingest FILE --category CAT]` | Inspect or extend the knowledge base |
| `rea-image mcp` | Run the MCP server over stdio |

Useful flags: `--no-vlm`, `--vlm`, `--semantic FILE`, `--no-knowledge`, `--max-side N`, `--overwrite`, `--quiet`, `--verbose`.

### Overwrite protection

REA Image refuses to replace existing generated files unless `--overwrite` is passed. `apply-review` regenerates on purpose and therefore overwrites by default; use `--no-overwrite` to protect the tree.

## Semantic review without an API key

The deterministic engine will not invent a subject's identity, material or scene. When no vision provider is configured, use the review flow:

```powershell
rea-image review photo.jpg -o out
# Open out/review/overview.jpg, out/review/overview_grid.jpg and out/review/subject_crop.jpg
# Fill out/review/review_answers.json (main_subject and scene_description are required)
rea-image apply-review photo.jpg -o out
```

`review_tasks.json` contains every question with a hint and a required flag. Blank answers are rejected rather than turned into guesses. Applying answers reruns the full analysis with `source="agent_review"` and rewrites the dossier and prompt.

## Vision providers

Providers are **off by default**. Credentials alone never trigger a network call. Opt in with `--vlm` or `REA_IMAGE_VLM=on`.

```dotenv
# OpenAI-compatible: OpenAI, OpenRouter, DashScope, vLLM, LM Studio, Ollama, ...
REA_IMAGE_VLM=on
REA_IMAGE_VLM_PROVIDER=openai
REA_IMAGE_VLM_BASE_URL=https://api.openai.com/v1
REA_IMAGE_VLM_API_KEY=...
REA_IMAGE_VLM_MODEL=gpt-4o-mini

# Gemini native
REA_IMAGE_VLM_PROVIDER=gemini
GEMINI_API_KEY=...
REA_IMAGE_GEMINI_MODEL=gemini-2.0-flash
```

`REA_IMAGE_VLM=auto` uses a provider only when complete credentials exist. See [docs/PROVIDERS.md](docs/PROVIDERS.md).

Provider failure is not fatal: the run continues deterministically, records `provider.status="failed"` and explains the limitation. A provider response is cached under `REA_IMAGE_CACHE_DIR` (default `~/.cache/rea-image`) so a rerun does not pay twice.

## MCP server

The server exposes exactly the ten required tools:

`analyse_image`, `analyse_composition`, `analyse_lighting`, `analyse_camera`, `analyse_colors`, `analyse_quality`, `generate_image_prompt`, `generate_negative_prompt`, `export_prompt_txt`, `export_analysis`.

Start it over stdio:

```powershell
rea-image mcp
# or
rea-image-mcp
# or
python -m rea_image.mcp_server
```

A typical agent sequence:

1. `analyse_image(image_path)` for the full dossier.
2. `analyse_composition` / `analyse_lighting` / `analyse_camera` when only one module is needed.
3. `generate_image_prompt` with a `semantic` object if the agent has looked at the image.
4. `export_analysis` to write the tree.

Every tool returns `{"ok": true, ...}` or a structured `{"ok": false, "code": ..., "error": ...}` envelope. See [docs/MCP.md](docs/MCP.md) for client configuration and schemas.

## Knowledge base

Built-in, dependency-free TF-IDF retrieval over curated documents in seven categories:

`photography`, `lighting`, `composition`, `camera`, `color_grading`, `image_quality`, `prompt_examples`.

```powershell
rea-image knowledge --stats
rea-image knowledge --search "soft window light portrait"
rea-image knowledge --ingest notes.pdf --category lighting
rea-image knowledge --index
```

Nothing is trained. User documents live under `./knowledge` or `REA_IMAGE_KNOWLEDGE_DIR`. PDF ingestion uses PyMuPDF (`pip install "rea-image[knowledge]"`). See [docs/KNOWLEDGE.md](docs/KNOWLEDGE.md).

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The suite covers loading, unsupported and corrupt files, EXIF orientation, metadata, aspect ratio, palette, composition, lighting, camera, quality, prompt coverage, TXT/JSON exports, overwrite protection, review/apply, knowledge ingestion, every CLI command, all ten MCP tools and a real stdio MCP handshake.

## Architecture in one page

REA Image adapts the strongest idea from [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video): keep deterministic measurement and sighted interpretation in separate lanes, and never average them into a fake certainty.

The reference project is a video reverse-engineering pipeline. Its `rea_video/aspects/base.py` defines an aspect as one production question with `measure`, per-shot and per-video reader fields, `interpret`, `summarize` and `check`; sources are kept apart as `measured`, `vlm` and `agent`, with a `prefer="measured"` or `prefer="seen"` policy per field. `pipeline.py` runs `decompose()`, decodes media once, allocates a limited VLM budget to the shots that pixel statistics are least sure about, and adds a whole-video pass. `vlm.py` supports Gemini and OpenAI-compatible endpoints with fallback models and media modes. `videomd.py` writes an agent-readable `VIDEO.md`, and `skills/rea-video/SKILL.md` packages the workflow as an operational skill. The codebase also carries audio, speech, OCR, motion, faces, overlays and remake integrations, which a still-image analyser does not need.

REA Image keeps the separation and drops the media machinery:

- `rea_image/analysis/` — one module per question (metadata, subject, composition, camera, lighting, background, colours, quality, style), each returning a typed result, evidence and private pixel extras.
- `rea_image/analysis/pipeline.py` — linear orchestration, contradiction handling, knowledge retrieval, prompt generation and quality checks.
- `rea_image/providers/` — configurable semantic readers (OpenAI-compatible and Gemini) plus normalisation; no provider means no invented semantics.
- `rea_image/prompt/` — universal prompt, negative prompt, model adaptations and a coverage checker that rejects model-specific syntax in the universal prompt.
- `rea_image/export/` — Markdown dossier, self-contained HTML report and the exact artefact tree.
- `rea_image/review.py` — the agent review workflow that supplies semantics without an API key.
- `rea_image/mcp_server.py` — the ten-tool MCP surface.
- `rea_image/knowledge/` — built-in documents, TF-IDF retrieval, optional ingestion.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full assessment and design decisions.

## Honest limitations

- Pixel measurements cannot recover an exact camera body, lens, aperture or shutter speed unless EXIF provides them.
- Style, lens class and depth-of-field strength are heuristics with confidence, not ground truth.
- The analyser works on a bounded RGB copy (default long side 1600 px); detail below that resolution is not measured.
- Animated images are analysed from their first frame; transparency is composited over white for measurement while the exported reference keeps alpha.
- No identity recognition is performed. Faces are reported as regions only.
- A prompt is not a guarantee of reconstruction. Identity, exact text and off-frame context must come from the reference.

## License

MIT. See [LICENSE](LICENSE).
