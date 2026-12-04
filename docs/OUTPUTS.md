# Output reference

Every full export writes the same tree. Paths are relative to the chosen output directory.

```text
out/
├── IMAGE.md
├── image_prompt.txt
├── negative_prompt.txt
├── analysis.json
├── report.html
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
    └── reference.png
```

`review` adds `review/`; `apply-review` keeps it and rewrites the rest.

## `image_prompt.txt`

The universal, model-independent reconstruction prompt. Natural-language prose, no model flags, no weights, no `--ar`. It covers subject, identity, placement/scale, composition, camera angle, lens/perspective, lighting, shadows, background, palette, grade, materials, depth of field, image quality, aspect ratio and reference fidelity.

When no semantic description is available, the prompt explicitly says that the subject and its identity must come from the reference image. It never invents a person or object.

## `negative_prompt.txt`

A comma-separated negative prompt tailored to the measurements: wrong subject, changed pose/clothing/background/crop/aspect ratio, wrong light direction, flat lighting, clipping, plastic skin, oversmoothing, HDR halos, artificial bokeh, invented text, watermark, collage, illustration, painting, 3D-render look. Depth-of-field and tonal terms are added only when the measurements justify them.

## `analysis.json`

The complete machine-readable contract. Top-level fields:

| Field | Contents |
| --- | --- |
| `schema_version` | `"1.0"` |
| `created_at` | UTC ISO timestamp |
| `source` | filename, redacted path, SHA-256, format, dimensions, analysis dimensions, file size |
| `metadata` | format, mode, megapixels, aspect ratio, orientation, alpha, animation, ICC, EXIF, GPS presence |
| `subject` | normalized box, area share, placement, isolation, faces, semantic kind |
| `composition` | framing, crop, thirds, symmetry, negative space, balance, horizon, lines, depth layers |
| `camera` | angle, height, roll, perspective, lens class, DoF, focus plane, EXIF summary |
| `lighting` | key direction/angle, quality, ratio/stops, fill, rim, ambient, shadows, clipping, temperature |
| `background` | palette, texture, complexity, depth, gradient, separation, blur |
| `colors` | palette, saturation, contrast, brightness, range, points, tints, white balance, grade, histogram |
| `quality` | sharpness, edge clarity, noise, grain, compression, motion blur, resolution class, overall |
| `style` | primary label, confidence, alternatives, cues, mood, notes |
| `semantic` | sighted description or `null` |
| `evidence` | full ledger of claims |
| `contradictions` | topic, detail, resolution, severity |
| `uncertainties` | image-level unknowns |
| `knowledge` | retrieved references with category, title, path, score, snippet |
| `prompt` | universal, negative, sections, quality, adaptations |
| `provider` | requested, status, provider, model, error, cached, duration |
| `limitations` | method boundaries |
| `export` | generator and timestamp |

The absolute input path is set to `null` in the export. The SHA-256 remains for reproducibility.

## Evidence files

Each module file has the same shape:

```json
{
  "module": "lighting",
  "source": {
    "filename": "still_life.png",
    "sha256": "...",
    "width": 1200,
    "height": 1600
  },
  "generated_at": "2026-12-04T12:00:00+00:00",
  "count": 12,
  "categories": {"observed": 4, "inferred": 8, "uncertain": 0},
  "evidence": [
    {
      "claim": "Key light reads as coming from camera left",
      "value": "camera left",
      "category": "inferred",
      "confidence": 0.66,
      "source": "pixel_measurement",
      "module": "lighting",
      "detail": ""
    }
  ]
}
```

The five required slices are `metadata`, `colors`, `composition`, `lighting` and `quality`. The others are written for completeness. `evidence/index.json` lists every module, its count and whether it is required.

## `IMAGE.md`

The agent-readable dossier. Sections:

1. Title and generation note
2. At a glance table
3. Reconstruction prompt and negative prompt
4. Prompt quality notes
5. Subject and scene (semantic, or an honest statement that it is unavailable)
6. Measured subject properties
7. Composition
8. Camera and perspective
9. Lighting
10. Colour and swatches
11. Background
12. Image quality
13. Photographic style
14. Evidence ledger grouped by observed/inferred/uncertain
15. Contradictions and resolutions
16. Uncertainties
17. Limitations
18. Knowledge references
19. Source and metadata
20. Reproduction command
21. Evidence rule reminder

## `report.html`

A single self-contained file:

- Inline CSS, no scripts.
- Preview embedded as a `data:image/jpeg;base64,...` URI.
- Palette chips rendered from measured hex values.
- Prompt and negative prompt in readable blocks.
- Module cards, prompt coverage, evidence details, contradictions, uncertainties, limitations, metadata.
- Print styles.
- No network requests, no external fonts, no remote images.

It can be opened offline, moved, emailed or archived.

## `assets/reference.png`

The full-resolution image after EXIF orientation, saved as PNG. Alpha is preserved. This is not the bounded analysis copy; it is the upright original pixels.

## Review files

`review/review_tasks.json` contains one task per semantic field with a question, hint, required flag and kind (`text`, `list`, `box`).

`review/review_answers.json` is the blank template. It includes `_instructions`, `_image`, `_sha256` and `_measured_hints` (measured box, placement, area share, composition, key light, DoF, palette, style). Fill the semantic fields; leave unknown fields `null`.

`review/overview.jpg`, `review/overview_grid.jpg` and `review/subject_crop.jpg` are the visual aids. The grid uses normalized 3×3 coordinates so a subject box can be read directly.

`review/README.md` restates the workflow.

## Overwrite behaviour

- `analyse -o`, `prompt -o`, `export`, `review`: refuse to replace existing generated files unless `--overwrite`.
- `apply-review`: overwrites by default because regeneration is the point; pass `--no-overwrite` to protect.
- A failure names the existing files and the flag needed.
