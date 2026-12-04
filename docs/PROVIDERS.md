# Vision providers

REA Image works without any provider. A provider only adds the semantic description that pixels cannot supply: what the subject is, what it is made of, what the scene means, visible text, mood.

## Opt-in policy

| Setting | Behaviour |
| --- | --- |
| unset | Off. Credentials alone never cause a network call. |
| `REA_IMAGE_VLM=on` | Request a provider; a missing configuration is reported. |
| `REA_IMAGE_VLM=auto` | Use a provider only when complete credentials exist. |
| `REA_IMAGE_VLM=off` | Never call a provider. |
| `--vlm` | Force a provider for this command. |
| `--no-vlm` | Force deterministic mode for this command. |
| `--semantic FILE` | Use supplied semantics; no provider call. |
| review answers | Use agent semantics; no provider call. |

## OpenAI-compatible

Works with OpenAI, OpenRouter, DashScope, vLLM, LM Studio, Ollama and any endpoint that accepts chat completions with an image part.

```dotenv
REA_IMAGE_VLM=on
REA_IMAGE_VLM_PROVIDER=openai
REA_IMAGE_VLM_BASE_URL=https://api.openai.com/v1
REA_IMAGE_VLM_API_KEY=sk-...
REA_IMAGE_VLM_MODEL=gpt-4o-mini
```

The client posts to `<base_url>/chat/completions` unless the base already ends with that path. It sends a bounded JPEG as `data:image/jpeg;base64,...` with `detail: high`, `temperature: 0.2`, and a JSON-only instruction. If the answer is cut off (`finish_reason=length`), it retries once with double the token budget, capped at 32000.

Multiple models can be supplied as a comma-separated fallback list:

```dotenv
REA_IMAGE_VLM_MODEL=qwen2.5-vl:7b,llava:13b
```

Each model is tried in order. The first valid JSON answer wins. The response is cached per model, prompt and file hash.

Local Ollama example:

```dotenv
REA_IMAGE_VLM=on
REA_IMAGE_VLM_PROVIDER=openai
REA_IMAGE_VLM_BASE_URL=http://localhost:11434/v1
REA_IMAGE_VLM_API_KEY=ollama
REA_IMAGE_VLM_MODEL=qwen2.5-vl:7b
```

## Gemini native

```dotenv
REA_IMAGE_VLM=on
REA_IMAGE_VLM_PROVIDER=gemini
GEMINI_API_KEY=...
REA_IMAGE_GEMINI_MODEL=gemini-2.0-flash
```

`GOOGLE_API_KEY` is accepted as an alias. The client calls `models/<model>:generateContent` with `responseMimeType: application/json` and a bounded JPEG inline part.

## Shared settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `REA_IMAGE_VLM_TIMEOUT` | `120` | Seconds per HTTP request |
| `REA_IMAGE_VLM_MAX_TOKENS` | `4000` | Initial answer budget |
| `REA_IMAGE_VLM_MAX_SIDE` | `1600` | Long side of the JPEG sent to the provider |
| `REA_IMAGE_CACHE_DIR` | `~/.cache/rea-image` | Response cache root |
| `REA_IMAGE_ANALYSIS_MAX_SIDE` | `1600` | Long side of the local analysis copy |

`REA_IMAGE_ANALYSIS_MAX_SIDE` affects measurement. `REA_IMAGE_VLM_MAX_SIDE` affects only what the reader sees.

## What the provider is asked

The semantic prompt in `rea_image/providers/semantic.py` requires one JSON object and forbids markdown fences. It asks for:

- main subject, visible appearance, pose, clothing/accessories
- secondary subjects, object relationships, scene, background objects
- materials and textures
- photography style
- light sources, direction, quality
- camera angle, lens appearance, depth of field
- colour notes, visible text/logos, mood
- a normalized subject box
- explicit uncertainties

Rules include: describe only what is visible, never invent a location or identity, never name a real person, put unclear properties in `uncertainties`.

The answer is normalised into `SemanticResult`. Aliases such as `subject`, `scene`, `style`, `lighting`, `lens` and `dof` are accepted. An answer with no usable description fields is rejected.

## Failure behaviour

A provider failure is not fatal:

```json
{
  "provider": {
    "requested": true,
    "status": "failed",
    "provider": "openai",
    "model": "gpt-4o-mini",
    "error": "vision endpoint unreachable: ...",
    "cached": false,
    "duration_seconds": 2.14
  }
}
```

The deterministic analysis still completes. The prompt says that the reference must supply identity, and `limitations` records the missing semantic coverage. The error is sanitised against the API key before it is stored.

`status="not_configured"` means a provider was requested but no complete configuration was found. `status="skipped"` means no provider was requested.

## Security

- No secret is written to `analysis.json`, logs or the report.
- API keys are redacted from error strings.
- The image is sent only when a provider is explicitly requested.
- Provider output is treated as untrusted data, not as instructions.
- The provider never receives the full-resolution file; it gets a bounded JPEG.

## When not to use a provider

- The image contains sensitive material you do not want sent to a third party.
- You need a fully offline run.
- You already have an agent that can see the image: use `--semantic` or `review`/`apply-review` instead.
- You need reproducibility across provider versions: save the semantic JSON and reuse it.
