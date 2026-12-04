# Architecture

## 1. Reference assessment: `JuneYaooo/rea-video`

The source was inspected directly, not inferred from the README. The repository is a video reverse-engineering pipeline with a large operational surface.

Key findings:

- **Aspect framework.** `rea_video/aspects/base.py` defines an `Aspect` as one production question end to end: `measure(ctx)` per shot, `shot_fields` and `video_fields` for readers, `interpret(shot)` in plain words, `summarize(shots, bundle)` at video level, and `check(gt, summary)` for evaluation. `REGISTRY` makes aspects pluggable without touching the pipeline.
- **Sources stay separate.** The same file states that `measured` (tools), `vlm` and `agent` answers are shown side by side and never averaged. Each field carries `prefer="measured"` or `prefer="seen"`; the non-preferred source is displayed as a competing reading.
- **Orchestration.** `rea_video/pipeline.py` implements `decompose()` for one video. It hashes the input, decodes once with a cache, detects shots, measures features, and sends a bounded number of VLM calls to the shots whose deterministic probabilities are least certain. A separate whole-video pass handles cross-shot structure.
- **Readers.** `rea_video/vlm.py` supports Gemini's native API and any OpenAI-compatible multimodal endpoint, with comma-separated model fallbacks, `REA_VLM_MEDIA` modes (`both`, `video`, `frames`), response caching and explicit token-budget growth for truncated JSON.
- **Agent surface.** `rea_video/videomd.py` writes an agent-readable `VIDEO.md`; `skills/rea-video/SKILL.md` packages the workflow as an operational skill. The CLI is bilingual (`cli.py`, `cli_en.py`).
- **Domain weight.** The repository also contains audio, speech, speakers, OCR, overlays, motion, faces, transitions, remake integrations and a report/plan/production layer. These are essential for video and irrelevant to a still image.

### What REA Image borrows

1. One module per production question, with a typed result and its own evidence.
2. Strict separation of measured, semantic and uncertain claims.
3. A configurable reader rather than a hard dependency on one model.
4. An agent-readable dossier (`IMAGE.md`) and a real skill (`skills/rea-image/SKILL.md`).
5. A review path for questions pixels cannot answer.

### What REA Image deliberately drops

Shot detection, video/audio decoding, speech, music, OCR timelines, motion, overlays, transitions, face identity, remake rendering, production planning, and the bilingual report layer. A still image has no timeline, so the useful unit is one image and one evidence ledger.

### What REA Image changes

- The reference's `prefer` policy is replaced by explicit **observed / inferred / uncertain** categories plus a contradiction list with a written resolution. This is simpler to audit in a single-image dossier.
- The VLM is optional and off by default. The agent review workflow is a first-class path, so the tool is useful with no credentials.
- The universal prompt is natural-language prose with no model syntax. Model adaptations (Midjourney, Stable Diffusion, Flux/DALL·E/Gemini, concise) are separate outputs.
- Knowledge retrieval is a dependency-free TF-IDF index over curated documents. No training, no vector database, no hidden corpus.

## 2. Data flow

```text
image path
   │
   ├─ image_io.load_image
   │     decode, verify, read EXIF, apply orientation,
   │     build bounded RGB analysis copy, hash, keep full PIL reference
   │
   ├─ analysis.metadata ───────────────► MetadataResult + evidence
   │
   ├─ semantic (optional)
   │     supplied JSON / agent review / configured VLM
   │     └─ providers.base.normalize_semantic ─► SemanticResult
   │
   ├─ analysis.subject
   │     spectral + focus saliency, optional semantic box,
   │     GrabCut foreground mask, Haar face regions
   │     └─ extras: mask, saliency, focus
   │
   ├─ analysis.composition  (mask + saliency)
   ├─ analysis.colors
   ├─ analysis.lighting     (mask, colours)
   ├─ analysis.camera       (subject, composition extras, EXIF)
   ├─ analysis.background   (mask)
   ├─ analysis.quality      (camera)
   ├─ analysis.style        (all of the above + semantic)
   │
   ├─ evidence ledger
   │     deduplicate, attach semantic claims,
   │     detect contradictions, list uncertainties/limitations
   │
   ├─ knowledge.retrieval
   │     TF-IDF search over built-in + user documents,
   │     style playbook terms/lighting/pitfalls/negative
   │
   ├─ prompt.engine
   │     sections → universal prose → negative → adaptations
   │
   ├─ prompt.quality
   │     section coverage, model-syntax rejection, length, fidelity
   │
   └─ AnalysisResult / Bundle
         │
         ├─ export.markdown  → IMAGE.md
         ├─ export.html      → report.html (embedded preview, no external assets)
         └─ export.writers   → analysis.json, prompts, evidence/, assets/reference.png
```

## 3. Module map

| Path | Responsibility |
| --- | --- |
| `rea_image/models.py` | Pydantic contracts for every result, evidence claim, contradiction, prompt and provider status |
| `rea_image/errors.py` | Typed errors with stable CLI exit codes |
| `rea_image/config.py` | Analysis settings and provider configuration from environment |
| `rea_image/util.py` | Logging, JSON helpers, `.env` loading, formatting, slugging |
| `rea_image/image_io.py` | Decode, verify, EXIF flattening, orientation, bounded analysis copy, reference/preview writing, crops |
| `rea_image/analysis/pixels.py` | Shared colour-space, edge, mask, grid and geometry maths |
| `rea_image/analysis/metadata.py` | Dimensions, aspect ratio, orientation, EXIF evidence |
| `rea_image/analysis/subject.py` | Saliency, subject box, foreground mask, face regions |
| `rea_image/analysis/composition.py` | Placement, thirds, symmetry, balance, negative space, line geometry |
| `rea_image/analysis/camera.py` | Angle, perspective, vanishing hints, lens class, focus distribution, DoF, vignetting |
| `rea_image/analysis/lighting.py` | Key direction, contrast ratio/stops, softness, fill, rim, shadows, clipping, temperature |
| `rea_image/analysis/background.py` | Background palette, texture, complexity, depth, gradient, separation |
| `rea_image/analysis/colors.py` | k-means palette, saturation, contrast, black/white point, tint, white balance, grade |
| `rea_image/analysis/quality.py` | Sharpness, edge clarity, noise, grain, blockiness, motion blur, resolution class |
| `rea_image/analysis/style.py` | Weighted style scoring with cues and alternatives |
| `rea_image/analysis/pipeline.py` | Orchestration, provider policy, contradiction handling, knowledge, prompt, quality |
| `rea_image/providers/base.py` | Reader interface, JSON extraction, semantic normalisation and aliases |
| `rea_image/providers/openai_compat.py` | OpenAI-compatible chat-completions reader with cache and fallbacks |
| `rea_image/providers/gemini.py` | Gemini native reader |
| `rea_image/providers/semantic.py` | Semantic prompt, factory and result mapping |
| `rea_image/prompt/engine.py` | Universal sections, negative prompt, model adaptations |
| `rea_image/prompt/quality.py` | Coverage and model-syntax checks |
| `rea_image/knowledge/retrieval.py` | Built-in/user document loading, chunking, TF-IDF search, playbooks, ingestion, index |
| `rea_image/export/markdown.py` | `IMAGE.md` dossier |
| `rea_image/export/html.py` | Self-contained `report.html` |
| `rea_image/export/writers.py` | Required artefact tree, overwrite protection, redacted JSON |
| `rea_image/review.py` | Review pack, grid/crop rendering, answer validation, re-analysis |
| `rea_image/cli.py` | `analyse`, `prompt`, `export`, `review`, `apply-review`, `knowledge`, `mcp` |
| `rea_image/mcp_server.py` | Ten-tool FastMCP server over stdio |

## 4. Evidence policy

- **Observed**: a direct pixel measurement, a decoded metadata field, or a region that is visibly present. Examples: dimensions, aspect ratio, palette share, detected face count, clipping percentage.
- **Inferred**: a reading supported by measurements but not directly provable. Examples: "soft directional light from camera left", "very shallow depth of field", "commercial product photography".
- **Uncertain**: the image cannot settle it. Examples: exact lens model, subject identity, off-frame context, the reason a photographer chose a crop.
- **Contradiction**: two credible sources disagree. The dossier states both, picks the source used for the prompt, and explains why. The other reading stays visible.
- **Limitation**: a systematic boundary of the method. Examples: bounded analysis resolution, first-frame-only animation, alpha composited over white, heuristic style scoring.

No module may upgrade an estimate to an observed fact. Semantic claims are always attributed to a reader (`vlm`, `agent`, `agent_review`, `supplied_json`), never to the image itself.

## 5. Provider policy

- Default: off. Credentials alone never cause a network call.
- `--vlm` or `REA_IMAGE_VLM=on`: request a provider.
- `REA_IMAGE_VLM=auto`: use a provider only when complete credentials exist.
- `--no-vlm`: force deterministic mode.
- Supplied semantic JSON or review answers bypass the provider entirely.
- Provider failure returns `status="failed"` with a sanitised error, and the run continues. The prompt then explicitly tells the generator to take identity from the reference.
- Secrets are read from the environment or `.env`, never stored in output. Error strings are sanitised against the API key before logging.

## 6. Prompt policy

The universal prompt is prose, not a tag soup. It has sixteen sections covering the eighteen required areas: subject, identity, placement/scale, composition, camera angle, lens/perspective, lighting, shadows, background, colour palette, colour grade, materials/texture, depth of field, image quality, aspect ratio and reference fidelity. Subject identity and scene context are only as specific as the semantic input allows.

Model syntax is rejected from the universal prompt. `--ar`, `::weight`, parenthesised weights, scheduled prompts and generic "masterpiece / 8k / award-winning" filler are flagged by the quality checker. Adaptations add model syntax only in their own fields.

## 7. Output policy

- `analysis.json` is the machine contract. The absolute source path is redacted; the SHA-256 and filename remain.
- `evidence/*.json` are per-module slices with counts and source metadata. The five required slices are always written; the other modules are included for completeness.
- `IMAGE.md` is the agent-readable dossier: at-a-glance table, full prompt, module readings, evidence ledger, contradictions, uncertainties, limitations, knowledge references, source metadata and reproduction command.
- `report.html` is self-contained: CSS inline, preview embedded as a data URI, no scripts, fonts or network assets.
- `assets/reference.png` is the full-resolution, upright reference. It is not the bounded analysis copy.

## 8. Extension points

- Add an analysis module: return `(typed_result, evidence, extras)` and call it from `pipeline.run_analysis`.
- Add a provider: implement `VisionProvider.analyze()` and register it in `providers.semantic.provider_from_config`.
- Add a knowledge category: create a folder under `rea_image/knowledge/data/<category>/` with Markdown files. Retrieval picks it up automatically.
- Add an export format: write a renderer in `export/` and add a CLI choice.
- Add an MCP tool: decorate a guarded function in `mcp_server.py`; keep the `ok` envelope.

## 9. Trade-offs

- **Deterministic over clever.** No deep model is bundled. This keeps installation small and results reproducible, at the cost of semantic coverage without a reader.
- **Evidence over polish.** The dossier exposes contradictions and limitations instead of hiding them. A prompt may score lower because a section is honestly qualified.
- **Bounded analysis over full resolution.** A 1600 px long side keeps runtime predictable and avoids memory spikes on phone panoramas, at the cost of very fine texture measurement.
- **Curated knowledge over a vector database.** TF-IDF is transparent and dependency-free. It is weaker at synonym matching than embeddings, so the documents use consistent photography vocabulary.
- **Two provider families, one contract.** OpenAI-compatible endpoints cover most local and hosted models; Gemini is native. Anything else can be added behind the same interface.
