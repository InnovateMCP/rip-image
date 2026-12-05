# Security Policy

## Supported versions

The latest commit on the default branch and the current `0.1.x` release line receive security fixes.

## Reporting a vulnerability

If you discover a security or privacy issue (such as credential leakage, path handling issues, or unsafe file decoding), please do **not** open a public issue with exploit details.

Instead, report it privately via GitHub Security Advisories on the repository (`Security -> Advisories -> Report a vulnerability`) or contact the maintainer listed in the repository metadata. Include steps to reproduce and the affected version.

## Built-in safety and privacy boundaries

- **No silent network calls:** Vision providers are disabled by default even when API keys exist in the environment. Network calls only occur on explicit opt-in (`--vlm`, `RIP_IMAGE_VLM=on|auto`, or `use_provider=true`).
- **Key redaction:** HTTP error messages from vision providers are scrubbed against the configured API key before logging or returning to callers.
- **GPS redaction:** `rip_image/image_io.py` records only whether GPS EXIF metadata exists (`gps_present: true/false`) and never extracts or writes coordinates.
- **Path redaction:** Exported `analysis.json` sets `source.path` to `null` by default so local machine paths are not leaked in shared bundles.
- **Decompression-bomb protection:** `load_image` enforces `MAX_PIXELS = 320_000_000` and checks file signatures before decoding.
- **Overwrite protection:** Export commands refuse to overwrite existing output trees unless `--overwrite` (`overwrite=True`) is explicitly passed.
