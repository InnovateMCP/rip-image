# Contributing to RIP Image

Thanks for looking at RIP Image. Contributions that improve measurement accuracy, catch edge cases, expand test coverage, or make the MCP/CLI experience cleaner are very welcome.

## Design principles to keep in mind

1. **Separate measurement from interpretation.** Pixel and EXIF claims are `observed`; heuristic readings (style, apparent focal class, lighting softness) are `inferred`; anything pixels cannot prove stays `uncertain`.
2. **Never fabricate semantic content.** Do not guess subject names, locations, identities, or lens models when no semantic input or vision provider was supplied.
3. **Keep vision providers optional.** Default runs must stay deterministic and offline with zero network calls unless the user opts in (`--vlm`, `RIP_IMAGE_VLM=on|auto`, or `use_provider=true`).
4. **Structured MCP errors.** Every MCP tool uses `_guard` and returns an `{"ok": true|false, ...}` JSON envelope instead of leaking raw exceptions.

## Local setup

```powershell
git clone https://github.com/InnovateMCP/rip-image.git
cd rip-image
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # Linux/macOS: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Run the test suite:

```powershell
pytest -v
```

## Making changes

- Create a branch from `main` / `master`: `git checkout -b fix/short-description` or `feat/short-description`.
- Keep changes focused and add unit/integration tests under `tests/`.
- Run `pytest -v` before opening a pull request.
- If you add or change an MCP tool, update `docs/MCP.md` and `tests/test_mcp.py`.
- If you add a built-in knowledge document under `rip_image/knowledge/data/<category>/`, start it with a single `# Title` heading and check `rip-image knowledge --stats`.

## Pull requests

1. Explain what problem the PR solves and how you tested it.
2. Include before/after output examples when changing prompt wording, analysis heuristics, or exports.
3. Keep unrelated files untouched.
