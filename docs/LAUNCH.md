# GitHub Launch, SEO & Growth Strategy — REA Image

This document records the repository identity, keyword research, competitor positioning, Google/GitHub discoverability notes, community growth plan, and launch announcements for `InnovateMCP/rea-image`.

---

## 1. GitHub Repository Identity

- **Account:** `InnovateMCP` (`https://github.com/InnovateMCP`)
- **Recommended repository name:** `rea-image`
  - Matches the Python package (`rea-image`), console scripts (`rea-image`, `rea-image-mcp`), and MCP server name (`FastMCP("rea-image")`).
  - Short, memorable, lowercase, easy to type.
  - Alternative if you want `mcp` in the repo slug: `rea-image-mcp`. (`rea-image` is cleaner because it is both a standalone Python CLI and an MCP server.)
- **GitHub About Description (157 chars, fits comfortably under GitHub's limit):**
  > MCP server and CLI for evidence-based image reverse engineering—measures pixels & EXIF locally and generates model-independent reconstruction prompts.
- **Website URL:** Leave blank (none exists yet; do not invent a URL).
- **GitHub Topics (recommended 12–15 topics):**
  `mcp`, `model-context-protocol`, `mcp-server`, `image-analysis`, `computer-vision`, `reverse-engineering`, `prompt-engineering`, `image-to-prompt`, `exif`, `opencv`, `python`, `fastmcp`, `ai-tools`, `claude-desktop`, `cursor`

---

## 2. GitHub & Google SEO Keyword Strategy

### Keyword tiers and relevance

- **Primary keywords:**
  - `mcp image analysis` — developers looking for an MCP server that inspects local images.
  - `model context protocol image` — standard MCP discovery query.
  - `image reverse engineering` — core concept (measuring how a shot was lit, framed, and graded).
  - `image to prompt mcp` — developers building prompt-reconstruction workflows in Claude/Cursor.
- **Secondary keywords:**
  - `offline image analysis python`, `opencv lighting composition analysis`, `exif metadata analyzer mcp`, `deterministic image prompt generator`, `fastmcp stdio server`.
- **Long-tail search phrases:**
  - `mcp server to extract color palette and lighting from image`
  - `model independent image reconstruction prompt generator`
  - `reverse engineer photo lighting camera angle python`
  - `claude desktop image analysis without api key`

### Google discoverability & whether a separate docs site helps

- GitHub READMEs rank well for exact repository names and niche `"mcp server ..."` queries, but a single GitHub README gives limited control over structured page titles, `<meta>` descriptions, and multi-page search intent.
- Once the repo gets initial traction, publishing `docs/` via **MkDocs Material on GitHub Pages** (`https://innovatemcp.github.io/rea-image/`) will give each guide (`MCP`, `CLI`, `Providers`, `Architecture`, `Knowledge`) its own crawlable URL, page title, and clean OpenGraph preview—without duplicating content. No ranking or placement guarantees can be made, but clean per-page technical documentation genuinely improves long-tail discoverability.

---

## 3. Competitor / Comparable MCP Project Research

Research across existing GitHub MCP vision/image repositories (`vision-mcp`, `ai-vision-mcp`, `mcp-vision`, `image-recognition-mcp`, `ai-image-mcp`, `MidjourneyMCP`) shows a consistent pattern:

- Most existing servers act as **thin API wrappers**: they base64-encode an image, forward it to OpenAI/OpenRouter/Ollama/Midjourney, and return raw prose.
- **What is missing in most competing repos:**
  1. **Zero-API-key deterministic measurements** (palette hex shares, contrast stops, clipping %, symmetry, rule-of-thirds distance, sharpness/noise/JPEG blockiness, EXIF extraction).
  2. **Explicit uncertainty & contradiction handling** (separating measured facts from VLM inferences).
  3. **Model-independent prompt validation** (rejecting `--ar` or `8k` filler from universal prompts).
  4. **Self-contained audit bundles** (`IMAGE.md`, `analysis.json`, offline `report.html`).

**How `rea-image` stands out:** Lead with *"works offline with real OpenCV/EXIF measurements—never invents camera specs or subject identity"* and show actual measured numbers alongside real tool JSON responses.

---

## 4. Organic GitHub Growth Strategy

- **First-impression clarity:** Banner + real measurement card (`still-life-measurements.png`) + copy-paste MCP config right above the fold in `README.md`.
- **Low-friction trial:** Because deterministic mode works without API keys, anyone can clone, run `pytest`, and call `rea-image analyse` or connect it to Claude Desktop/Cursor in under 2 minutes.
- **Directory submissions (legitimate, manual PRs):**
  - Submit `InnovateMCP/rea-image` to curated awesome-MCP lists (e.g., `punkpeye/awesome-mcp-servers`, `wong2/awesome-mcp-servers`, `modelcontextprotocol/servers` community list where eligible).
- **Good First Issues:** Label future roadmap items (`verify` mode, `assets/edges.png` export, additional style playbooks) with `good first issue` and `help wanted` once the repo is live.
- **No artificial growth:** Zero bots, star exchanges, or automated engagement.

---

## 5. Ready-to-Use Social Media Launch Content

### LinkedIn Post

> I just open-sourced **REA Image** — a Model Context Protocol (MCP) server and Python CLI for evidence-based image reverse engineering.
>
> Whenever you ask a multimodal chatbot how a photo was made or to write a recreation prompt, it usually guesses: it invents focal lengths, makes up hex colors, and blurs measurements with assumptions.
>
> I wanted something more honest and auditable for agent workflows. REA Image splits the problem in two:
>
> - **Deterministic measurements (no API key needed):** Uses OpenCV, NumPy, and Pillow to measure dominant k-means palettes, contrast ratio in stops, key-light quadrant, highlight/shadow clipping, symmetry, rule-of-thirds placement, focus distribution, sharpness/noise/JPEG blockiness, and EXIF tags (with GPS coordinates automatically redacted).
> - **Separate semantic lane:** Never fabricates subject identity or materials. Semantics come only from your MCP client looking at the image, an offline review pack (`review` / `apply-review`), or an opted-in OpenAI-compatible/Gemini vision model.
>
> It exposes 10 guarded `stdio` MCP tools, asks whether you'd like to add extra features before finalizing the prompt, and exports a full dossier (`IMAGE.md`, `analysis.json`, `image_prompt.txt`, and an offline `report.html`).
>
> Code, docs, and real sample outputs are on GitHub:
> https://github.com/InnovateMCP/rea-image
>
> #ModelContextProtocol #MCP #OpenSource #ComputerVision #Python #AIAgents #PromptEngineering #DeveloperTools

### X / Twitter Launch Post (or Thread Starter)

> Most image-to-prompt tools just send your photo to a VLM and guess.
>
> I built **REA Image** — an open-source MCP server + Python CLI that measures pixels & EXIF locally first, keeps `observed` / `inferred` / `uncertain` claims separate, and writes model-independent reconstruction prompts.
>
> - Works offline (no API key required)
> - 10 FastMCP `stdio` tools
> - Built-in prompt quality gate & `extra_features` add-on
> - Exports `IMAGE.md`, `analysis.json`, and self-contained `report.html`
>
> GitHub: https://github.com/InnovateMCP/rea-image
>
> #MCP #ModelContextProtocol #OpenSource #Python #ComputerVision #AIAgents

### Reddit Post (`r/mcp` / `r/LocalLLaMA` / `r/Python`)

**Title:** `I built REA Image: an offline-first MCP server & Python CLI for evidence-based image reverse engineering (no VLM key required)`

**Body:**
> Hey everyone,
>
> I built **REA Image**, a Python CLI and 10-tool FastMCP (`stdio`) server for breaking down still images and building reconstruction prompts.
>
> **Why not just ask a vision LLM?**
> Vision models are great at naming subjects and materials, but bad at telling you measured hex palettes, contrast ratios in stops, clipping percentages, or EXIF vs. visual perspective contradictions. They also tend to invent exact lens models or camera settings when none exist.
>
> **How REA Image works:**
> - **Deterministic pixel & EXIF lane (runs offline with OpenCV/NumPy/Pillow):** measures subject saliency/GrabCut mask, rule-of-thirds distance, bilateral symmetry, key-light quadrant & stops, focus map, Laplacian/Tenengrad sharpness, JPEG blockiness, and EXIF (GPS coordinates are never extracted/exported).
> - **Semantic lane (strictly opt-in):** either your multimodal MCP client supplies visible details, you fill an offline review pack (`rea-image review`), or you explicitly opt into an OpenAI-compatible (Ollama/LM Studio/OpenAI/OpenRouter) or Gemini endpoint.
> - **Output:** labels every claim as `observed`, `inferred`, or `uncertain`, checks prompt coverage, asks if you want to add any extra features before finalizing, and exports `IMAGE.md`, `analysis.json`, `image_prompt.txt`, `negative_prompt.txt`, and an offline `report.html`.
>
> Repo (MIT licensed, 72 tests): https://github.com/InnovateMCP/rea-image
>
> Would love feedback on the measurement heuristics, MCP tool ergonomics, or what add-ons (like original-vs-generated verification or ControlNet edge/mask exports) would be most useful next.

### Dev.to / Hashnode Technical Article Outline

**Title:** *Why Your AI Image-to-Prompt Tool Hallucinates (and How I Built an Evidence-First MCP Server in Python)*

1. **The Problem:** Why forwarding an image straight to a VLM produces confident hallucinations (fake lenses, uncalibrated color names, hidden contradictions).
2. **Design Principle:** Separating `observed`, `inferred`, and `uncertain` evidence lanes (inspired by `JuneYaooo/rea-video`, adapted from video to still photography).
3. **Under the Hood:** Measuring subject isolation (spectral saliency + GrabCut), lighting ratios in linear Rec. 709 luminance, focus-map depth of field, and k-means palettes in OpenCV/NumPy.
4. **Building the 10-Tool FastMCP Server:** Why structured `{"ok": true|false, "code": ...}` envelopes and explicit `REA_IMAGE_VLM` opt-in matter for agents.
5. **Live Demo:** Walking through `still_life.png` CLI output, `mcp-tools-demo.md`, and the `extra_features` add-on flow.
6. **What I Learned & Roadmap:** Real bugs caught before launch (`.gitignore` ignoring `rea_image/analysis/`, off-center lighting `NaN` slices, physical vs. 35 mm focal lengths) and what's next (`verify` mode, mask/edge exports).
7. **Links:** `https://github.com/InnovateMCP/rea-image`.

---

## 6. Hashtag Sets

- **LinkedIn:** `#ModelContextProtocol #MCP #OpenSource #ComputerVision #Python #AIAgents #PromptEngineering #DeveloperTools #ImageAnalysis`
- **X / Twitter:** `#MCP #ModelContextProtocol #OpenSource #Python #ComputerVision #AIAgents #BuildInPublic`
- **Dev.to / Hashnode tags:** `mcp`, `python`, `opensource`, `computervision`, `ai`
