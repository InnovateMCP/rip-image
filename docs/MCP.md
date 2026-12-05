# MCP server

REA Image runs as a local stdio MCP server. It reads local image files, returns JSON, and writes only when an export tool is called with `output_dir`.

## Start

```powershell
rea-image mcp
# or
rea-image-mcp
# or
python -m rea_image.mcp_server
```

The server loads `.env` from its working directory. Providers remain off unless `REA_IMAGE_VLM=on`/`auto` or a tool passes `use_provider: true`.

## Tools

| Tool | Required | Optional | Returns |
| --- | --- | --- | --- |
| `analyse_image` | `image_path` | `max_side`, `semantic`, `use_provider`, `knowledge`, `extra_features`, `prompt_mode`, `output_dir`, `overwrite` | Summary + full analysis + optional outputs |
| `analyse_composition` | `image_path` | `max_side`, `semantic` | Composition result + evidence |
| `analyse_lighting` | `image_path` | `max_side`, `semantic` | Lighting result + evidence |
| `analyse_camera` | `image_path` | `max_side`, `semantic` | Camera result + evidence |
| `analyse_colors` | `image_path` | `max_side`, `semantic` | Colour result + evidence |
| `analyse_quality` | `image_path` | `max_side`, `semantic` | Quality result + evidence |
| `generate_image_prompt` | `image_path` | `max_side`, `semantic`, `knowledge`, `extra_features`, `prompt_mode` | Standalone remake prompt (`mode='text'`), negative prompt, sections, adaptations, quality, `addon_question` |
| `generate_negative_prompt` | `image_path` | `max_side`, `semantic`, `knowledge` | Negative prompt + quality |
| `export_prompt_txt` | `image_path`, `output_dir` | `max_side`, `semantic`, `knowledge`, `extra_features`, `prompt_mode`, `overwrite` | Paths to `image_prompt.txt` and `negative_prompt.txt` |
| `export_analysis` | `image_path`, `output_dir` | `max_side`, `semantic`, `knowledge`, `extra_features`, `prompt_mode`, `overwrite` | Complete artefact tree |

All ten are registered on startup and listed by `tools/list`.

## Semantic object

Pass a `semantic` object only with things you can see. Omit it when the agent has not looked at the image; the deterministic result is still valid and honestly limited.

```json
{
  "main_subject": "a terracotta vase with dried stems and two pieces of fruit",
  "subject_appearance": "matte clay with visible throwing rings",
  "subject_pose": "upright on a wooden table",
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

Aliases such as `subject`, `scene`, `style`, `lighting`, `lens` and `dof` are accepted. Unknown keys are ignored. An object with no usable description is rejected.

## Response envelope

Success:

```json
{
  "ok": true,
  "image": "still_life.png",
  "summary": {"style": "...", "prompt_score": 100, "...": "..."},
  "analysis": {"schema_version": "1.0", "...": "..."}
}
```

Failure:

```json
{
  "ok": false,
  "code": "input_error",
  "error": "image not found: C:\\images\\missing.png"
}
```

Codes: `input_error`, `unsupported_format`, `corrupt_image`, `image_too_large`, `config_error`, `provider_error`, `output_error`, `output_exists`, `analysis_error`, `internal_error`.

Tools do not raise protocol errors for expected failures. This lets an agent read the code and recover (for example, pass `overwrite: true` after `output_exists`).

## Client configuration

Any MCP client that supports stdio can launch the server. Use an absolute interpreter path if the client does not inherit your shell.

Claude Desktop / Claude Code style:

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

Generic local server:

```json
{
  "name": "rea-image",
  "transport": "stdio",
  "command": ["/path/to/rea-image/.venv/bin/rea-image", "mcp"],
  "cwd": "/path/to/rea-image"
}
```

## Typical agent loop

1. Call `analyse_image` with only `image_path`.
2. Read `summary.provider_status` and `analysis.uncertainties`.
3. If semantic coverage is missing and the agent can see the image, call `generate_image_prompt` with a `semantic` object.
4. Before presenting the prompt, ask the user: *"Would you like to add extra features in the image?"* If yes, re-run with `extra_features`.
5. If the dossier is wanted on disk, call `export_analysis` with `output_dir`.
6. If `output_exists` is returned, ask the user before passing `overwrite: true`.

## Security and privacy

- The server reads local paths only. It does not fetch URLs.
- Output is written only under the requested `output_dir`.
- Absolute source paths are redacted from `analysis.json`.
- GPS coordinates are never returned; only presence.
- No identity recognition is performed.
- Provider errors are sanitised before they reach the response.
- Provider use is explicit. A configured key alone does not cause a call.
