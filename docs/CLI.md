# CLI reference

```text
rip-image [--version] <command> ...
```

All commands write progress to stderr and data to stdout. `--format json` keeps stdout valid JSON even when the command fails, so scripts can parse one envelope.

## Global behaviour

- Supported inputs: JPEG, MPO, PNG, WebP, TIFF, BMP, GIF, PPM and JPEG 2000.
- Animated inputs use the first frame and say so in the metadata.
- EXIF orientation is applied before analysis and before the reference is written.
- GPS coordinates are never emitted; only `gps_present` is recorded.
- Existing generated files are protected unless `--overwrite` is passed.
- `--quiet` hides informational logs; `--verbose` adds debug logs. Both go to stderr.

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | Unexpected failure |
| `2` | Input error: missing, unsupported, corrupt or too large |
| `3` | Configuration error |
| `4` | Provider error |
| `5` | Output error, including overwrite protection |
| `6` | Analysis error |
| `130` | Interrupted |

## `analyse`

```powershell
rip-image analyse image.png
rip-image analyse image.png -o out
rip-image analyse image.png -o out --format json
rip-image analyse image.png --format markdown
rip-image analyse image.png --no-vlm
rip-image analyse image.png --vlm
rip-image analyse image.png --semantic description.json
rip-image analyse image.png --no-knowledge --max-side 1200
```

| Option | Default | Meaning |
| --- | --- | --- |
| `-o, --output DIR` | none | Write the complete artefact tree |
| `--format` | `text` | `text`, `json` or `markdown` on stdout |
| `--max-side` | `1600` | Long side of the RGB analysis copy |
| `--semantic FILE` | none | JSON description supplied by an agent or person |
| `--vlm` | off | Force a configured vision provider |
| `--no-vlm` | off | Never call a provider |
| `--no-knowledge` | off | Skip knowledge retrieval |
| `--mode` | `text` | `text` (standalone remake prompt) or `reference` (with reference image) |
| `--extra TEXT` | none | Extra features to add to the prompt |
| `--ask-extra` | off | Ask interactively whether to add extra features |
| `--no-ask` | off | Never prompt interactively for extra features |
| `--overwrite` | off | Replace existing generated files |
| `--quiet`, `--verbose` | off | Logging level |

Without `-o`, `analyse` prints a summary and the universal prompt. With `-o`, it prints the summary and the paths it wrote. In an interactive terminal (`text` output without `--quiet` or `--no-ask`), `analyse`, `prompt`, `export`, and `apply-review` ask whether you would like to add extra features before generating the prompt.

## `prompt`

```powershell
rip-image prompt image.png
rip-image prompt image.png --negative
rip-image prompt image.png --adapt midjourney
rip-image prompt image.png --adapt stable_diffusion
rip-image prompt image.png --format json
rip-image prompt image.png -o out
```

`--adapt` choices: `midjourney`, `stable_diffusion`, `flux_dalle_gemini`, `concise`. With `-o`, the full artefact tree is written so the prompt has a durable home.

`--format json` returns:

```json
{
  "ok": true,
  "universal": "...",
  "negative": "...",
  "sections": {"main_subject": "...", "...": "..."},
  "adaptations": {"midjourney": "...", "...": "..."},
  "quality": {"score": 100, "passed": true, "issues": [], "warnings": [], "coverage": {}},
  "output": null
}
```

## `export`

```powershell
rip-image export image.png --format txt -o out
rip-image export image.png --format json -o out
rip-image export image.png --format markdown -o out
rip-image export image.png --format html -o out
rip-image export image.png -o out
```

Always writes the complete tree. `--format` chooses what is printed after the export:

- `txt` prints the path to `image_prompt.txt`.
- `json` prints the full analysis JSON.
- `markdown` prints `IMAGE.md`.
- `html` prints the path to `report.html`.
- `summary` (default) prints the output directory.

If `-o` is omitted, the directory is `<image-stem>-rip-image` next to the input.

## `review` and `apply-review`

```powershell
rip-image review photo.jpg -o out
# Fill out/review/review_answers.json
rip-image apply-review photo.jpg -o out
rip-image apply-review photo.jpg -o out --answers other.json
rip-image apply-review photo.jpg -o out --no-overwrite
```

`review` writes the full dossier plus:

```text
out/review/
├── README.md
├── review_tasks.json       # questions, hints, required flags
├── review_answers.json     # blank template with measured hints
├── overview.jpg
├── overview_grid.jpg       # normalized 3x3 grid
└── subject_crop.jpg
```

`main_subject` and `scene_description` are required. Every other field may stay `null`. Applying answers reruns the analysis with `source="agent_review"` and rewrites the tree. `apply-review` overwrites by default because regeneration is its purpose.

## `knowledge`

```powershell
rip-image knowledge --stats
rip-image knowledge --search "soft window light portrait"
rip-image knowledge --search "warm grade" --category color_grading --limit 3
rip-image knowledge --ingest notes.pdf --category lighting
rip-image knowledge --ingest notes.md --category composition
rip-image knowledge --index
rip-image knowledge --user-dir ./my-knowledge --stats
```

Categories used by the built-in corpus:

`photography`, `lighting`, `composition`, `camera`, `color_grading`, `image_quality`, `prompt_examples`.

Custom categories are allowed for user documents. PDF ingestion requires PyMuPDF.

## `mcp`

```powershell
rip-image mcp
```

Runs the MCP server over stdio. Equivalent entry points:

```powershell
rip-image-mcp
python -m rip_image.mcp_server
```

## Environment

```dotenv
RIP_IMAGE_ANALYSIS_MAX_SIDE=1600
RIP_IMAGE_CACHE_DIR=
RIP_IMAGE_KNOWLEDGE_DIR=
RIP_IMAGE_VLM=off            # off | on | auto
RIP_IMAGE_VLM_PROVIDER=openai
RIP_IMAGE_VLM_BASE_URL=https://api.openai.com/v1
RIP_IMAGE_VLM_API_KEY=
RIP_IMAGE_VLM_MODEL=gpt-4o-mini
RIP_IMAGE_VLM_TIMEOUT=120
RIP_IMAGE_VLM_MAX_TOKENS=4000
RIP_IMAGE_VLM_MAX_SIDE=1600
GEMINI_API_KEY=
RIP_IMAGE_GEMINI_MODEL=gemini-2.0-flash
```

A local `.env` in the working directory is loaded without overriding already-set environment variables.
