<p align="center">
  <img src="docs/assets/banner.png" alt="REA Image — Image analysis and prompt reconstruction MCP server" width="100%">
</p>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2f6b4f" alt="MIT License"></a>
  <a href="docs/MCP.md"><img src="https://img.shields.io/badge/MCP-10%20tools%20(stdio)-8a4b2a" alt="MCP Server (10 Tools)"></a>
  <a href=".github/workflows/ci.yml"><img src="https://github.com/InnovateMCP/rea-image/actions/workflows/ci.yml/badge.svg" alt="CI Tests"></a>
</p>

# REA Image

**An MCP server and Python CLI that inspects an image locally and writes a clear prompt to recreate it—no API key required.**

Give it any photo or picture. It measures the colors, lighting, framing, camera angle, sharpness, and camera metadata (EXIF) directly from the pixels, separates facts from guesses, and builds a ready-to-use prompt plus a clean report.

---

## What this MCP does

When you ask a normal AI chatbot to describe a photo or write a prompt, it guesses. It often makes up hex colors, invents lens numbers like "85mm", and mixes facts with assumptions.

**REA Image** measures the image first, then builds the prompt:

- **Works offline, no API key needed:** Measures colors, brightness, shadows, focus, framing, and EXIF locally on your computer.
- **Never guesses what's in the photo:** If no AI vision reader is enabled, it only reports what it measured and asks you (or your AI assistant) to describe the subject.
- **Ask before finalizing:** Before giving you the prompt, it asks *"Would you like to add extra features in the image?"* and blends your changes (like *"golden sunset"* or *"add mist"*) cleanly into the prompt.
- **10 focused MCP tools:** Your AI assistant can run the whole breakdown or check just one part (only colors, only lighting, only camera, or only quality).

---

## Examples (3 real outputs)

Every example below includes the input image, measured stats, generated prompt, and full report (`IMAGE.md`, `analysis.json`, `report.html`, `evidence/`).

### 1. Still Life (`3:4` portrait)
- **Measured:** `1200 × 1600 px`, `still-life` / `commercial` (`0.95` symmetry), backlit (`5.75:1`), `100/100` prompt score.
- **Files:** [`IMAGE.md`](docs/examples/still-life/IMAGE.md) · [`image_prompt.txt`](docs/examples/still-life/image_prompt.txt) · [`analysis.json`](docs/examples/still-life/analysis.json)

![Still life measurement summary and color palette](docs/screenshots/still-life-measurements.png)

### 2. Brutalist Architecture (`43:24` landscape)
- **Measured:** `1376 × 768 px`, `architectural photography` (`0.89` symmetry), high-contrast sunlight (`11.63:1`), `very sharp`, `100/100` prompt score.
- **Files:** [`IMAGE.md`](docs/examples/architecture/IMAGE.md) · [`image_prompt.txt`](docs/examples/architecture/image_prompt.txt) · [`analysis.json`](docs/examples/architecture/analysis.json)

![Architectural colonnade measurement summary and color palette](docs/screenshots/architecture-measurements.png)

### 3. Minimalist Product (`3:4` portrait)
- **Measured:** `896 × 1200 px`, `commercial / product photography`, matte-black kettle occupying `23.9%` of the frame with generous off-white space, `100/100` prompt score.
- **Files:** [`IMAGE.md`](docs/examples/minimalist-product/IMAGE.md) · [`image_prompt.txt`](docs/examples/minimalist-product/image_prompt.txt) · [`analysis.json`](docs/examples/minimalist-product/analysis.json)

![Minimalist product measurement summary and color palette](docs/screenshots/product-measurements.png)

### Offline review grid (`rea-image review`)
When running offline without an API key, `rea-image review` also creates a 3×3 grid and a close-up crop of the main subject so you or your AI assistant can inspect it easily:

| 3×3 Grid (`overview_grid.jpg`) | Subject Crop (`subject_crop.jpg`) |
| --- | --- |
| <img src="docs/screenshots/still-life-review-grid.jpg" alt="Normalized 3x3 composition grid overlay" width="300"> | <img src="docs/screenshots/still-life-subject-crop.jpg" alt="Cropped main subject image" width="220"> |

Live captured terminal & MCP tool runs: [`docs/demonstrations/mcp-tools-demo.md`](docs/demonstrations/mcp-tools-demo.md) and [`docs/demonstrations/cli-demo.md`](docs/demonstrations/cli-demo.md).

---

## What the 10 MCP tools do

Every tool returns clean JSON (`{"ok": true, ...}` on success, or `{"ok": false, "code": "...", "error": "..."}` on error).

| Tool | What it does |
| --- | --- |
| `analyse_image` | Runs the full check (colors, lighting, camera, framing, quality, EXIF) and builds the prompt. |
| `analyse_colors` | Finds the main color palette (hex codes + %), brightness, contrast, and color tone. |
| `analyse_lighting` | Finds light direction, light softness, shadow contrast, and bright/dark clipping. |
| `analyse_camera` | Estimates camera angle, tilt/roll, blur/depth of field, and reads EXIF camera info. |
| `analyse_composition` | Measures framing, subject placement, rule-of-thirds alignment, symmetry, and empty space. |
| `analyse_quality` | Checks sharpness, grain/noise, JPEG block artifacts, and resolution. |
| `generate_image_prompt` | Writes the reconstruction prompt (plus Midjourney, Stable Diffusion, Flux/DALL·E, and short versions). |
| `generate_negative_prompt` | Writes a "what to avoid" negative prompt matched to the photo. |
| `export_prompt_txt` | Saves `image_prompt.txt` and `negative_prompt.txt` to a folder. |
| `export_analysis` | Saves the full folder: prompts, `IMAGE.md`, `analysis.json`, `report.html`, and `evidence/`. |

---

## Quick install

Requires **Python 3.10+**.

```powershell
git clone https://github.com/InnovateMCP/rea-image.git
cd rea-image
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Linux/macOS: source .venv/bin/activate
python -m pip install -e .
```

Optional extras:

```powershell
# Add PDF support for custom photography notes
python -m pip install -e ".[knowledge]"

# Add test tools (pytest)
python -m pip install -e ".[dev]"
```

Check that it works:

```powershell
rea-image --version
```

---

## Connect to Claude Desktop, Cursor, or any MCP client

Point your MCP client's config to the Python inside `.venv`:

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

Once connected, you can simply tell your AI assistant:
- *"Use `rea-image` to analyze `photo.jpg` and give me a prompt to recreate it."*
- *"Check the lighting and color palette of `product.png`."*
- *"Export a full report for `portrait.jpg` into `./out`."*

---

## Using it from the command line (CLI)

```powershell
# Analyze one image and print the summary + prompt
rea-image analyse photo.jpg

# Save prompts, JSON data, Markdown report, and HTML report to a folder
rea-image analyse photo.jpg -o out/photo

# Add extra features directly into the prompt
rea-image prompt photo.jpg --extra "warm sunset glow"

# Get a prompt formatted for Midjourney or Stable Diffusion
rea-image prompt photo.jpg --adapt midjourney
rea-image prompt photo.jpg --adapt stable_diffusion

# Offline review flow (when you don't use an API key)
rea-image review photo.jpg -o out/photo
# Fill out/photo/review/review_answers.json, then run:
rea-image apply-review photo.jpg -o out/photo
```

---

## Optional AI vision setup (off by default)

By default, **REA Image never makes any network calls**—even if API keys exist in `.env`.

If you want it to automatically describe what is inside the photo using OpenAI, Ollama, OpenRouter, or Gemini, copy [`.env.example`](.env.example) to `.env` and turn it on:

```dotenv
REA_IMAGE_VLM=on
REA_IMAGE_VLM_PROVIDER=openai
REA_IMAGE_VLM_BASE_URL=https://api.openai.com/v1
REA_IMAGE_VLM_API_KEY=your-key-here
REA_IMAGE_VLM_MODEL=gpt-4o-mini
```

Or use `--vlm` on any command. See [`docs/PROVIDERS.md`](docs/PROVIDERS.md) for Ollama and Gemini setups.

---

## Privacy & safety

- **No hidden uploads:** Images stay on your machine unless you turn on `--vlm` / `REA_IMAGE_VLM`.
- **GPS removed:** If a photo contains GPS location data, REA Image notes `gps_present: true` and never reads or exports your coordinates.
- **Paths hidden:** Exported `analysis.json` hides your local folder path (`path: null`).
- **Safe overwrites:** Won't overwrite existing output folders unless you pass `--overwrite`.

---

## Documentation

- [`docs/MCP.md`](docs/MCP.md) — MCP tools, inputs, error codes, and client setup
- [`docs/CLI.md`](docs/CLI.md) — All CLI commands and flags
- [`docs/OUTPUTS.md`](docs/OUTPUTS.md) — Output files (`IMAGE.md`, `report.html`, `analysis.json`, `evidence/`)
- [`docs/PROVIDERS.md`](docs/PROVIDERS.md) — OpenAI, Ollama, and Gemini setup
- [`docs/KNOWLEDGE.md`](docs/KNOWLEDGE.md) — Searching and adding photography notes
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Internal design and evidence rules

---

## Project structure

```text
rea-image/
├── rea_image/
│   ├── analysis/       # Pixel & EXIF analyzers (colors, lighting, camera, composition, quality, style)
│   ├── export/         # IMAGE.md, self-contained report.html, JSON & prompt writers
│   ├── knowledge/      # Built-in photography guides & search
│   ├── prompt/         # Prompt builder, negative prompt, adaptations, quality check
│   ├── providers/      # Optional OpenAI-compatible & Gemini vision readers
│   ├── cli.py          # Command-line tool
│   └── mcp_server.py   # 10-tool MCP server (stdio)
├── skills/rea-image/   # Agent skill instructions (SKILL.md)
├── docs/               # Guides, demos, and screenshots
└── tests/              # Automated test suite
```

---

## Honest limits

- Cannot guess an exact camera or lens model if EXIF metadata was stripped from the file.
- Does not identify people (faces are only counted as regions).
- Animated GIFs/WebPs check the first frame only.
- A prompt helps recreate the style, layout, lighting, and colors—the original photo remains the source of truth for exact identity and details.

---

## Contributing & License

- Contributions welcome! Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).
- Security issues: [`SECURITY.md`](SECURITY.md).
- Inspired by [JuneYaooo/rea-video](https://github.com/JuneYaooo/rea-video) (adapted from video analysis to still images).
- **MIT License** — see [`LICENSE`](LICENSE).
