# Changelog

All notable changes to REA Image are documented in this file.

## [0.1.0] - 2026-12-05

### Added
- Deterministic still-image analysis pipeline across `metadata`, `subject`, `composition`, `camera`, `lighting`, `background`, `colors`, `quality`, and `style`.
- Evidence ledger separating `observed`, `inferred`, and `uncertain` claims, plus contradiction detection and explicit limitations.
- Model-independent universal prompt engine, tailored negative prompts, model adaptations (`midjourney`, `stable_diffusion`, `flux_dalle_gemini`, `concise`), and prompt quality scoring.
- Optional `extra_features` add-on across prompt engine, pipeline, CLI (`--extra`, `--ask-extra`, `--no-ask`), MCP server, exports, and `SKILL.md` so users are asked if they want to add extra features before receiving the final prompt.
- FastMCP stdio server (`rea-image-mcp` / `rea-image mcp`) exposing 10 guarded tools with structured `ok` envelopes.
- Offline agent review workflow (`review` / `apply-review`) generating `overview.jpg`, `overview_grid.jpg`, `subject_crop.jpg`, `review_tasks.json`, and `review_answers.json`.
- Dependency-free TF-IDF knowledge base with optional PyMuPDF PDF ingestion.
- Exporters for `IMAGE.md`, `analysis.json`, `report.html` (self-contained with embedded preview), `image_prompt.txt`, `negative_prompt.txt`, `evidence/*.json`, and `assets/reference.png`.
- Optional OpenAI-compatible and Google Gemini vision providers with response caching and API-key redaction.

### Fixed
- `.gitignore` now ignores `/analysis/` at repo root instead of `rea_image/analysis/`.
- Fixed off-center subject quadrant `NaN` / empty-slice warning in `analyze_lighting`.
- Fixed camera roll calculation for near-vertical lines in `composition._line_geometry`.
- Separated physical `FocalLength` from `FocalLengthIn35mmFilm` in `camera.py` and restored focal-length contradiction detection in `pipeline.py`.
- Guarded thin/tiny images in `camera._vignetting` and `analyze_camera`.
- Fixed negative prompt adding `"missing rim light"` when no rim light was detected.
- Fixed EXIF `gps_present` propagation, exposure-time reciprocal rounding (`0.8 s`), file handle cleanup, and `apply_orientation=False` flag in `image_io.py`.
- Fixed `<think>...</think>` stripping and alias overwriting in `providers/base.py`.
- Fixed `limit <= 0` edge case in `KnowledgeBase.search` and typed `InputError` handling for invalid `semantic` inputs in `mcp_server.py`.
