<p align="center">
  <img src="docs/assets/banner.png" alt="REA Image — Evidence-based image reverse engineering MCP server and CLI" width="100%">
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2f6b4f" alt="MIT License"></a>
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/MCP-stdio%20(10%20tools)-8a4b2a" alt="MCP Server (10 Tools)"></a>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/InnovateMCP/rea-image/actions/workflows/ci.yml/badge.svg" alt="CI Tests"></a>
</p>

# REA Image

**An MCP server and Python CLI that reverse-engineers still images from measurable pixel and EXIF evidence—keeping observed facts separate from inferred guesses and producing model-independent reconstruction prompts.**

Most "image-to-prompt" tools just send a picture to a vision LLM and hope the description sounds accurate. They frequently guess focal lengths, invent hex colors, smooth over contradictions, and require an API key just to tell you how bright or sharp a photo is.

**REA Image** takes the opposite approach: it measures what is actually in the file first (pixels, luminance ratios, clipping, focus distribution, symmetry, k-means palette, and EXIF tags), labels every claim as `observed`, `inferred`, or `uncertain`, and builds a structured reconstruction prompt and dossier from that evidence.

---

## Why I built this

When you ask a vision chatbot to write an image prompt, two problems show up immediately:

1. **False certainty.** A model will confidently write *"shot on 85mm f/1.4"* or *"warm golden hour"* even when there is no EXIF data or the shadow tint is actually neutral.
2. **No audit trail.** You cannot see which parts of the prompt came from pixels vs. visual guessing, and you cannot call just a lighting check or palette extractor as a deterministic tool inside an agent loop.

I wanted an MCP server that behaves like an honest photography technician: measure everything pixels can settle locally with OpenCV and NumPy, keep semantic descriptions in a separate lane (from an agent review, a JSON file, or an optional VLM), and flag contradictions instead of hiding them.

---

## Key features

- **10 focused MCP tools (`stdio`)** — run a full image breakdown (`analyse_image`), query a single aspect (`analyse_composition`, `analyse_lighting`, `analyse_camera`, `analyse_colors`, `analyse_quality`), build prompts (`generate_image_prompt`, `generate_negative_prompt`), or export bundles (`export_prompt_txt`, `export_analysis`).
- **Offline by default, zero API key required** — deterministic pixel + EXIF measurements run locally with no network calls. Credentials in `.env` never trigger external API calls unless you explicitly opt in (`--vlm`, `REA_IMAGE_VLM=on|auto`, or `use_provider=true`).
- **Evidence ledger with strict separation** — every claim is categorized as `observed`, `inferred`, or `uncertain`, with confidence scores and explicit source attribution.
- **No fabricated semantics** — when no vision provider or semantic JSON is supplied, the engine does not invent subject identity, materials, or scene context. Use the built-in `review` / `apply-review` workflow (or pass `semantic` directly from a multimodal MCP client) instead.
- **Interactive extra-features add-on** — before presenting a generated prompt, the MCP instructions, skill, and interactive CLI ask *"Would you like to add extra features in the image?"* and merge requested additions cleanly into the prompt (`--extra` / `extra_features`) while preserving reference fidelity.
- **Model-independent prompts + adaptations** — generates clean natural-language prose (rejecting `--ar`, `::weight`, and generic filler like `8k`/`masterpiece`), plus separate adaptations for `midjourney`, `stable_diffusion`, `flux_dalle_gemini`, and `concise`.
- **Self-contained dossier exports** — writes `IMAGE.md`, `image_prompt.txt`, `negative_prompt.txt`, `analysis.json`, `report.html` (embedded preview, zero external network assets), `evidence/*.json`, and `assets/reference.png`.
- **Privacy and safety guards** — redacts GPS coordinates (only `gps_present` is kept), strips machine paths from `analysis.json`, sanitizes API keys out of error strings, blocks overwrites unless `--overwrite` is passed, and enforces a 320 MP decompression-bomb limit.

---

## How it works

```mermaid
flowchart LR
    A[Image Path] --> B[image_io.load_image<br/>Verify, EXIF, Orient, Hash]
    B --> C[metadata + pixels<br/>OpenCV / NumPy / Pillow]
    C --> D{Semantic Input?}
    D -- Supplied / Agent Review --> E[normalize_semantic]
    D -- Opt-in VLM --> F[OpenAI-compat / Gemini]
    D -- None --> G[Deterministic Only]
    E & F & G --> H[9 Analysis Modules<br/>Subject, Composition, Camera,<br/>Lighting, Background, Colors,<br/>Quality, Style]
    H --> I[Evidence Ledger +<br/>Contradictions + TF-IDF Knowledge]
    I --> J[Prompt Engine + Quality Gate<br/>+ Optional extra_features]
    J --> K[MCP JSON / CLI /<br/>IMAGE.md / report.html]
```

Every analysis run follows a linear pipeline in [`rea_image/analysis/pipeline.py`](rea_image/analysis/pipeline.py):
1. Load and validate the image (`JPEG`, `MPO`, `PNG`, `WEBP`, `TIFF`, `BMP`, `GIF`, `PPM`, `JPEG2000`), apply EXIF orientation, and build a bounded RGB copy (`max_side`, default `1600` px) while keeping the full-resolution reference image intact.
2. Run deterministic measurements across subject saliency/GrabCut/Haar faces, composition geometry, camera perspective/DoF/vignetting, lighting quadrants/contrast stops, background separation, k-means color palette/CCT estimate, image quality (Laplacian/Tenengrad/noise/blockiness), and weighted style scoring.
3. Merge optional semantic observations (from an MCP client, `review_answers.json`, `--semantic`, or an opted-in VLM), detect cross-source contradictions (e.g. EXIF 35 mm focal length vs. apparent perspective, or pixel key-light direction vs. semantic text), and compile uncertainties.
4. Retrieve matching terminology from the built-in TF-IDF photography knowledge base and generate the universal prompt, negative prompt, adaptations, and quality score (`0–100`).

---

## Visual demonstration

Below are genuine outputs generated from [`tests/fixtures/still_life.png`](tests/fixtures/still_life.png) (a deterministic synthetic test image).

### 1. Measured summary & k-means palette
![Actual measurement summary and palette swatches extracted from still_life.png](docs/screenshots/still-life-measurements.png)

### 2. Agent semantic-review pack (`rea-image review`)
When running without an API key, `review` generates a normalized 3×3 grid overlay and a full-resolution subject crop so an agent or human can inspect and fill `review_answers.json`:

| Composition grid (`overview_grid.jpg`) | Subject crop (`subject_crop.jpg`) |
| --- | --- |
| <img src="docs/screenshots/still-life-review-grid.jpg" alt="Normalized 3x3 composition grid overlay generated by rea-image review" width="320"> | <img src="docs/screenshots/still-life-subject-crop.jpg" alt="Full-resolution subject crop generated by rea-image review" width="240"> |

See the full generated dossier in [`docs/examples/still-life/IMAGE.md`](docs/examples/still-life/IMAGE.md) and captured live outputs in [`docs/demonstrations/mcp-tools-demo.md`](docs/demonstrations/mcp-tools-demo.md) and [`docs/demonstrations/cli-demo.md`](docs/demonstrations/cli-demo.md).

---

## Requirements & Installation

- **Python 3.10+** (tested on Python 3.10–3.12)
- Core dependencies: `numpy`, `opencv-python-headless`, `Pillow`, `pydantic`, `mcp`

```powershell
git clone https://github.com/InnovateMCP/rea-image.git
cd rea-image
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Linux/macOS: source .venv/bin/activate
python -m pip install -e .
```

Optional extras:

```powershell
# PDF ingestion for the local knowledge base (PyMuPDF)
python -m pip install -e ".[knowledge]"

# Development & test dependencies (pytest + PyMuPDF)
python -m pip install -e ".[dev]"
```

Verify installation:

```powershell
rea-image --version
rea-image --help
```

---

## Configuration & environment variables

Copy [`.env.example`](.env.example) to `.env` only if you want to opt into an external vision provider or customize cache/resolution settings. **Providers remain off unless you pass `--vlm` or set `REA_IMAGE_VLM=on` (or `auto`).**

| Variable | Default | Purpose |
| --- | --- | --- |
| `REA_IMAGE_VLM` | unset (off) | `on` (force provider), `auto` (use if credentials exist), `off` |
| `REA_IMAGE_VLM_PROVIDER` | auto-detected | `openai` (any OpenAI-compatible chat endpoint) or `gemini` |
| `REA_IMAGE_VLM_BASE_URL` | — | Base URL for OpenAI-compatible API (e.g. `https://api.openai.com/v1` or `http://localhost:11434/v1`) |
| `REA_IMAGE_VLM_API_KEY` | — | API key for OpenAI-compatible endpoint |
| `REA_IMAGE_VLM_MODEL` | — | Comma-separated model list with fallback order |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY` | — | API key for native Gemini (`gemini` provider) |
| `REA_IMAGE_GEMINI_MODEL` | `gemini-2.0-flash` | Gemini model name |
| `REA_IMAGE_VLM_TIMEOUT` | `120` | HTTP request timeout in seconds |
| `REA_IMAGE_VLM_MAX_TOKENS` | `4000` | Max response tokens |
| `REA_IMAGE_VLM_MAX_SIDE` | `1600` | Long edge (px) of the JPEG sent to a provider |
| `REA_IMAGE_ANALYSIS_MAX_SIDE` | `1600` | Long edge (px) of the local measurement copy |
| `REA_IMAGE_CACHE_DIR` | `~/.cache/rea-image` | VLM response cache directory |
| `REA_IMAGE_KNOWLEDGE_DIR` | `./knowledge` | Optional user Markdown/TXT/PDF knowledge root |

See [`docs/PROVIDERS.md`](docs/PROVIDERS.md) for Ollama, OpenRouter, OpenAI, and Gemini examples.

---

## Connecting to MCP clients

Start the server manually over `stdio` with any of:

```powershell
rea-image mcp
# or
rea-image-mcp
# or
python -m rea_image.mcp_server
```

### Claude Desktop / Claude Code / Cursor (`mcpServers`)

Use the absolute path to your `.venv` Python interpreter so the client does not rely on shell activation:

```json
{
  "mcpServers": {
    "rea-image": {
      "command": "/path/to/rea-image/.venv/bin/python",
      "args": ["-m", "rea_image.mcp_server"],
      "cwd": "/path/to/rea-image"
    }
  }
}
```

Windows example:

```json
{
  "mcpServers": {
    "rea-image": {
      "command": "C:\\path\\to\\rea-image\\.venv\\Scripts\\python.exe",
      "args": ["-m", "rea_image.mcp_server"],
      "cwd": "C:\\path\\to\\rea-image"
    }
  }
}
```

See [`docs/MCP.md`](docs/MCP.md) for full tool schemas and error codes.

---

## Available MCP tools

All 10 tools return a JSON envelope (`{"ok": true, ...}` or `{"ok": false, "code": "...", "error": "..."}`) rather than raising opaque protocol errors.

| Tool | Required args | Optional args | What it returns |
| --- | --- | --- | --- |
| `analyse_image` | `image_path` | `max_side`, `semantic`, `use_provider`, `knowledge`, `extra_features`, `output_dir`, `overwrite` | Summary, full typed dossier, optional disk export |
| `analyse_composition` | `image_path` | `max_side`, `semantic` | Framing, thirds, symmetry, balance, negative space |
| `analyse_lighting` | `image_path` | `max_side`, `semantic` | Key-light direction, contrast ratio/stops, fill, rim, clipping |
| `analyse_camera` | `image_path` | `max_side`, `semantic` | Angle, perspective, apparent lens class, DoF, EXIF summary |
| `analyse_colors` | `image_path` | `max_side`, `semantic` | Dominant/secondary/accent swatches, temperature, grade |
| `analyse_quality` | `image_path` | `max_side`, `semantic` | Sharpness, noise, grain, JPEG blockiness, motion blur |
| `generate_image_prompt` | `image_path` | `max_side`, `semantic`, `knowledge`, `extra_features` | Universal prompt, negative prompt, sections, adaptations, quality score, `addon_question` |
| `generate_negative_prompt` | `image_path` | `max_side`, `semantic`, `knowledge` | Tailored negative prompt + quality report |
| `export_prompt_txt` | `image_path`, `output_dir` | `max_side`, `semantic`, `knowledge`, `extra_features`, `overwrite` | Writes `image_prompt.txt` and `negative_prompt.txt` |
| `export_analysis` | `image_path`, `output_dir` | `max_side`, `semantic`, `knowledge`, `extra_features`, `overwrite` | Writes full dossier tree (`IMAGE.md`, `analysis.json`, `report.html`, `evidence/`, `assets/`) |

---

## Usage examples & sample outputs

### Live MCP call (`generate_image_prompt`)

Actual captured request/response from [`docs/demonstrations/mcp-tools-demo.md`](docs/demonstrations/mcp-tools-demo.md):

```json
{
  "image_path": "tests/fixtures/still_life.png",
  "semantic": {
    "main_subject": "a terracotta ceramic vase holding dried stems, flanked by a red apple and a yellow quince",
    "photography_style": "still-life photography",
    "light_direction": "soft directional light from camera left and slightly above",
    "subject_box": [0.36, 0.22, 0.33, 0.5]
  },
  "extra_features": "subtle warm dust motes in the window beam"
}
```

Response excerpt:

```json
{
  "ok": true,
  "image": "still_life.png",
  "extra_features": "subtle warm dust motes in the window beam",
  "quality": {
    "score": 100,
    "passed": true,
    "issues": [],
    "warnings": []
  },
  "semantic_available": true,
  "provider_status": "ok",
  "addon_question": "Would you like to add extra features in the image?"
}
```

### CLI commands

```powershell
# 1. Deterministic analysis (offline, no VLM)
rea-image analyse photo.jpg --no-vlm

# 2. Export full dossier, HTML report, JSON, and prompts
rea-image analyse photo.jpg -o out/photo

# 3. Generate prompt with user-requested extra features
rea-image prompt photo.jpg --extra "warm golden hour sunbeams" --adapt midjourney

# 4. Offline agent/human review workflow (no API key needed)
rea-image review photo.jpg -o out/photo
# Edit out/photo/review/review_answers.json, then:
rea-image apply-review photo.jpg -o out/photo

# 5. Search or extend the built-in photography knowledge base
rea-image knowledge --search "soft window light portrait"
rea-image knowledge --ingest notes.pdf --category lighting
```

More examples: [`docs/CLI.md`](docs/CLI.md), [`docs/OUTPUTS.md`](docs/OUTPUTS.md), and [`docs/KNOWLEDGE.md`](docs/KNOWLEDGE.md).

---

## Project structure

```text
rea-image/
├── rea_image/
│   ├── analysis/          # metadata, subject, composition, camera, lighting, background, colors, quality, style, pipeline
│   ├── export/            # IMAGE.md, self-contained report.html, JSON/text bundle writers
│   ├── knowledge/         # TF-IDF retriever, PDF/MD ingestion, built-in photography guides & style playbooks
│   ├── prompt/            # 16-section universal prompt engine, negative builder, adaptations, quality gate
│   ├── providers/         # OpenAI-compatible & Gemini vision readers + semantic normalizer
│   ├── cli.py             # CLI entry points (analyse, prompt, export, review, apply-review, knowledge, mcp)
│   ├── mcp_server.py      # FastMCP stdio server (10 guarded tools)
│   ├── image_io.py        # Decoding, EXIF flattening, orientation, safety limits, crops
│   ├── review.py          # Offline review pack generator & answer applier
│   └── models.py          # Pydantic contracts (Evidence, AnalysisResult, PromptResult, etc.)
├── skills/rea-image/      # Agent skill instructions (SKILL.md)
├── docs/                  # Architecture, CLI, MCP, providers, outputs, demos, examples, screenshots
├── tests/                 # 72 unit, CLI, export, knowledge, and live stdio MCP tests
├── .env.example           # Placeholder environment configuration
└── pyproject.toml         # Package metadata and scripts (rea-image, rea-image-mcp)
```

---

## Troubleshooting

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `provider_status: "not_configured"` | `--vlm` or `REA_IMAGE_VLM=on` used without valid credentials | Set `REA_IMAGE_VLM_*` or `GEMINI_API_KEY` in `.env`, or use `--semantic` / `review` |
| `output_exists` error | Target directory already has generated files | Pass `--overwrite` (CLI) or `overwrite: true` (MCP) |
| Prompt score below `75` | No semantic description supplied (subject identity missing) | Pass `semantic`, run `rea-image review`, or enable a VLM |
| `rea-image` not found in MCP client | Virtualenv is not on the host app's `PATH` | Point `"command"` in MCP config directly to `.venv/Scripts/python.exe` (or `.venv/bin/python`) |
| `unsupported_format` / `corrupt_image` | Non-image file or truncated image | Re-export as PNG/JPEG/WebP |

---

## Limitations

- **Unrecoverable EXIF details:** Pixel measurements cannot determine exact camera body, lens model, aperture, shutter speed, or ISO when EXIF is stripped.
- **Heuristics stay heuristics:** Photographic style, apparent focal-length class, and depth-of-field strength are confidence-weighted estimates, not ground truth.
- **Bounded analysis resolution:** Measurements run on a bounded RGB copy (default long edge `1600` px); micro-texture below that scale is not measured.
- **First-frame / alpha handling:** Animated images (GIF/WebP) use the first frame only; transparent images are composited over white for pixel measurements while preserving alpha in `assets/reference.png`.
- **No identity recognition:** Faces are detected purely as normalized bounding regions to indicate person presence, never identified.

---

## Roadmap

- **Verification mode (`verify`):** Compare an original reference image against a reconstructed output (palette drift, subject placement IoU, contrast ratio, lighting direction match) and output a delta score + fix brief.
- **Conditioning asset exports:** Save the already-computed GrabCut subject mask, Canny/Laplacian edge map, and focus map directly to `assets/` for ControlNet/inpainting workflows.
- **Targeted edit/relight prompt mode:** Lock the measured subject while changing only background or lighting conditions.
- **Batch style extraction:** Summarize shared palette, contrast, and framing across a folder of reference shots.

---

## Contributing & Security

- Contributions are welcome—see [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- To report security or privacy bugs, see [`SECURITY.md`](SECURITY.md).
- Changelog: [`CHANGELOG.md`](CHANGELOG.md).

## Acknowledgements

REA Image adapts the core evidence-separation design from [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) (keeping deterministic pixel measurements and sighted semantic readings in separate lanes rather than averaging them into false certainty) and reimplements it from scratch for still images. See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for details.

## License

MIT License. See [LICENSE](LICENSE).
