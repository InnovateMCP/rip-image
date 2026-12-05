---
name: rea-image
description: Reverse-engineer a still image into an evidence-based reconstruction dossier and a model-independent prompt. Use when the user asks how a photo or still was made, wants a prompt that recreates a reference image, needs composition/lighting/camera/colour/quality analysis, or wants an auditable image breakdown with observed, inferred and uncertain claims. Works without an API key through an agent review workflow.
---

# REA Image

Use this skill to turn a reference still image into:

- `image_prompt.txt` — a universal, model-independent reconstruction prompt
- `negative_prompt.txt` — a tailored negative prompt
- `IMAGE.md` — an agent-readable dossier
- `analysis.json` — the full typed result and evidence ledger
- `report.html` — a self-contained visual report
- `evidence/*.json` and `assets/reference.png`

The method is measurement first, interpretation second, and never invention. The reference image remains the authority for identity and anything outside the frame.

## When to use

- "How was this photo lit / framed / graded?"
- "Write a prompt that recreates this image."
- "What lens or camera angle does this look like?"
- "Break this image down for a moodboard or a shoot."
- "Is this AI-generated or a photograph?" — report the evidence and its limits, not a verdict.
- "Make a reusable analysis an agent can read."

## When not to use

- The user only wants a quick caption. Use a vision model directly.
- The user wants the image edited or generated. This skill analyses and prompts; it does not render.
- The image is a video, a 3D scene or a document scan. Use the appropriate tool.
- The user asks for a person's identity, location or private metadata. Refuse that part; describe visible appearance only.

## Setup

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Check:

```powershell
rea-image --version
rea-image --help
```

If the script is not on `PATH`, use `.\.venv\Scripts\rea-image.exe`.

## Workflow

### 1. Inspect the request and the image

Confirm the image path and what the user wants: a prompt, a technical breakdown, a style reading, or all three. Open the image yourself if you can. Do not rely on the filename.

### 2. Run the deterministic analysis

```powershell
rea-image analyse "IMAGE" --no-vlm -o "OUT" --format json
```

Read the JSON summary and, importantly:

- `prompt.quality.score` and `issues`
- `uncertainties`
- `contradictions`
- `provider.status`
- `semantic` (null when no description was supplied)

The deterministic run is reproducible and makes no network call.

### 3. Decide how to supply semantics

Pixels can measure geometry, light and colour. They cannot name the subject, read materials, transcribe text or describe mood. Choose one path:

**A. You can see the image (recommended, no API key).** Write a semantic JSON file using only visible evidence:

```json
{
  "main_subject": "a terracotta vase with dried stems and two pieces of fruit",
  "subject_appearance": "matte clay with visible throwing rings",
  "subject_pose": "upright on a wooden table, centred",
  "objects_relationships": "apple to the right, quince to the left, vase behind both",
  "scene_description": "a quiet interior still life beside a window",
  "background_objects": ["plaster wall", "wooden table"],
  "materials_textures": "matte clay, waxy fruit skin, coarse wood grain",
  "photography_style": "still-life photography",
  "light_sources": ["large window at camera left"],
  "light_direction": "soft light from camera left and slightly above",
  "light_quality": "soft, warm, moderate contrast",
  "camera_angle": "slightly above table height",
  "depth_of_field": "subject sharp, background softly defocused",
  "color_notes": "warm earth palette",
  "mood": "calm and rustic",
  "subject_box": [0.36, 0.22, 0.33, 0.5]
}
```

Then:

```powershell
rea-image analyse "IMAGE" --semantic semantic.json -o "OUT" --overwrite
```

**B. Use the review pack.** Best when a person will fill the answers:

```powershell
rea-image review "IMAGE" -o "OUT"
# Open OUT/review/overview.jpg, overview_grid.jpg and subject_crop.jpg
# Fill OUT/review/review_answers.json
rea-image apply-review "IMAGE" -o "OUT"
```

**C. Use a configured provider.** Only when the user has opted in:

```powershell
rea-image analyse "IMAGE" --vlm -o "OUT"
```

Never fabricate a semantic description. If you cannot see the image, say so and use the deterministic result or ask the user to fill the review file.

### 4. Verify the result

Check all of these before reporting:

- `prompt.quality.passed` is true, or explain the issues.
- The universal prompt contains the aspect ratio and an explicit reference-fidelity instruction.
- The universal prompt has no `--ar`, `::weight`, parenthetical weights or generic "masterpiece/8k" filler.
- `image_prompt.txt`, `negative_prompt.txt`, `IMAGE.md`, `analysis.json`, `report.html`, `evidence/` and `assets/reference.png` exist.
- The evidence ledger contains observed and inferred claims.
- Contradictions have a written resolution.
- No absolute path or GPS coordinate appears in `analysis.json`.

Useful commands:

```powershell
rea-image export "IMAGE" --format txt -o "OUT" --overwrite
rea-image prompt "IMAGE" --semantic semantic.json --negative
rea-image prompt "IMAGE" --semantic semantic.json --adapt midjourney
```

### 5. Ask about extra features and report to the user

Before providing the generated prompt, ask the user: **"Would you like to add extra features in the image?"** If yes, regenerate the prompt with those additions using `--extra "..."` (CLI) or `extra_features="..."` (MCP) before presenting it.

Lead with the deliverable, then the evidence:

1. The prompt path and a short reading of the image.
2. What is measured (frame, palette, light direction, DoF, quality).
3. What is inferred (style, lens class, mood).
4. What is uncertain (exact lens, identity, off-frame context).
5. Any contradiction and how it was handled.
6. How to use the prompt: universal first; adaptations only when the user names a model.

Quote the prompt only if the user wants to read it. Otherwise point to `image_prompt.txt`.

## MCP alternative

If the host exposes REA Image as an MCP server, use:

1. `analyse_image(image_path=...)`
2. `generate_image_prompt(image_path=..., semantic={...})` when you have looked at the image
3. Ask the user: *"Would you like to add extra features in the image?"* — if yes, call `generate_image_prompt(image_path=..., semantic={...}, extra_features="...")`
4. `export_analysis(image_path=..., output_dir=..., extra_features=...)` to write the tree

Read `summary.provider_status` and `analysis.uncertainties` before trusting the prompt. If a tool returns `{"ok": false, "code": "output_exists"}`, ask before passing `overwrite: true`.

## Prompt usage

- **Universal prompt:** use as-is for any model that accepts natural language. Do not add model flags.
- **Midjourney adaptation:** already includes `--ar`; add `--v` or `--stylize` only if the user asks.
- **Stable Diffusion adaptation:** includes separate positive and negative blocks. Use both.
- **Flux / DALL·E / Gemini:** use the universal prompt.
- **Concise adaptation:** use when the model has a short context window or the user wants a one-paragraph brief.

The prompt is a reconstruction brief, not a guarantee. Identity, exact text and off-frame context still come from the reference.

## Evidence discipline

- **Observed:** measured or directly visible. State it plainly.
- **Inferred:** a reading supported by evidence. Say "reads as" or "appears".
- **Uncertain:** the image cannot settle it. Say so.
- Never promote a heuristic to a fact.
- Never name a real person from a face.
- Never invent a location, camera body, lens model or photographer.
- Never hide a contradiction; explain which source drove the prompt and why.
- Never claim the prompt recovers hidden information.

## Common failures

| Symptom | Cause | Fix |
| --- | --- | --- |
| `provider.status="not_configured"` | `--vlm` without complete credentials | Use `--semantic`, `review`, or configure a provider |
| Prompt score below 75 | Missing semantic subject, short prompt or model syntax | Supply semantics; do not add flags to the universal prompt |
| `output_exists` | Existing generated files | Ask, then pass `--overwrite` |
| `unsupported_format` | Not a still image or unsupported codec | Convert to PNG/JPEG first |
| `corrupt_image` | Truncated or malformed file | Re-export from the source |
| Review answers rejected | No `main_subject` and no `scene_description` | Fill at least one; do not guess the rest |
| Lighting direction contradicts the semantic reader | Shading is ambiguous or retouched | Keep both; the dossier records the resolution |

## Files worth reading

- `IMAGE.md` for the human/agent narrative.
- `analysis.json` for exact values and the full ledger.
- `evidence/lighting.json` and `evidence/camera.json` when the user challenges a reading.
- `report.html` for a shareable visual summary.
