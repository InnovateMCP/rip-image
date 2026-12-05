"""Self-contained HTML report.

No external stylesheets, scripts, fonts or images are referenced. The preview is
embedded as a data URI so the report can be moved or opened offline.
"""

from __future__ import annotations

import html
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from ..image_io import LoadedImage, image_data_uri
from ..models import AnalysisResult, EvidenceCategory
from ..util import human_bytes

CATEGORY_CLASS = {
    EvidenceCategory.OBSERVED: "observed",
    EvidenceCategory.INFERRED: "inferred",
    EvidenceCategory.UNCERTAIN: "uncertain",
}

CSS = """
:root {
  color-scheme: light;
  --bg: #f4f1ea;
  --panel: #fffdf8;
  --ink: #1e1b18;
  --muted: #6b645b;
  --line: #ddd4c6;
  --accent: #8a4b2a;
  --accent-soft: #f0e2d4;
  --observed: #2f6b4f;
  --inferred: #8a5a12;
  --uncertain: #7a3b5e;
  --radius: 14px;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--ink);
  font: 16px/1.62 "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
}
main { max-width: 1180px; margin: 0 auto; padding: 40px 28px 80px; }
header.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
  gap: 32px;
  align-items: start;
  border-bottom: 1px solid var(--line);
  padding-bottom: 32px;
  margin-bottom: 32px;
}
h1, h2, h3 { font-family: "Avenir Next", "Segoe UI", Helvetica, Arial, sans-serif; line-height: 1.18; }
h1 { font-size: clamp(2rem, 4vw, 3.1rem); margin: 0 0 10px; letter-spacing: -0.02em; }
h2 { font-size: 1.45rem; margin: 0 0 14px; }
h3 { font-size: 1.05rem; margin: 22px 0 10px; }
p { margin: 0 0 12px; }
.lede { color: var(--muted); font-size: 1.08rem; max-width: 62ch; }
.kicker {
  font-family: "Avenir Next", "Segoe UI", sans-serif;
  text-transform: uppercase;
  letter-spacing: 0.14em;
  font-size: 0.72rem;
  color: var(--accent);
  font-weight: 700;
  margin-bottom: 12px;
}
.preview { border-radius: var(--radius); overflow: hidden; border: 1px solid var(--line); background: #ddd; }
.preview img { display: block; width: 100%; height: auto; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 18px; }
.card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 20px 22px;
}
.card h2 { font-size: 1.08rem; letter-spacing: 0.01em; }
.card h2 .tag { font-weight: 400; color: var(--muted); font-size: 0.78rem; margin-left: 6px; }
.metric { display: flex; justify-content: space-between; gap: 18px; padding: 7px 0; border-bottom: 1px dashed var(--line); }
.metric:last-child { border-bottom: 0; }
.metric span:first-child { color: var(--muted); }
.metric span:last-child { text-align: right; font-weight: 600; }
.prompt-box {
  background: #211d19;
  color: #f6efe5;
  border-radius: var(--radius);
  padding: 22px;
  white-space: pre-wrap;
  font: 0.92rem/1.65 "SFMono-Regular", Consolas, "Liberation Mono", monospace;
  overflow-wrap: anywhere;
}
.negative { background: #2c2325; }
.swatches { display: flex; flex-wrap: wrap; gap: 12px; margin: 12px 0 4px; }
.swatch { width: 112px; border-radius: 10px; overflow: hidden; border: 1px solid var(--line); background: var(--panel); }
.swatch .chip { height: 64px; }
.swatch .meta { padding: 8px 9px; font: 0.72rem/1.35 "Avenir Next", "Segoe UI", sans-serif; }
.swatch .meta b { display: block; font-size: 0.78rem; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td { text-align: left; padding: 9px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-family: "Avenir Next", "Segoe UI", sans-serif; font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
tbody tr:last-child td { border-bottom: 0; }
.badge { display: inline-block; border-radius: 999px; padding: 1px 9px; font: 0.7rem/1.7 "Avenir Next", "Segoe UI", sans-serif; font-weight: 700; letter-spacing: 0.04em; }
.badge.observed { background: #e2f0e8; color: var(--observed); }
.badge.inferred { background: #f7ebd4; color: var(--inferred); }
.badge.uncertain { background: #f2e3ec; color: var(--uncertain); }
.score { font-size: 2.2rem; font-weight: 700; line-height: 1; }
.score small { font-size: 0.9rem; color: var(--muted); font-weight: 400; }
details { border: 1px solid var(--line); border-radius: 10px; padding: 10px 14px; background: var(--panel); margin-bottom: 10px; }
summary { cursor: pointer; font-family: "Avenir Next", "Segoe UI", sans-serif; font-weight: 600; }
.callout { border-left: 4px solid var(--accent); background: var(--accent-soft); padding: 14px 18px; border-radius: 0 10px 10px 0; margin: 16px 0; }
ul, ol { margin: 0 0 12px; padding-left: 22px; }
li { margin: 5px 0; }
footer { margin-top: 44px; padding-top: 20px; border-top: 1px solid var(--line); color: var(--muted); font-size: 0.86rem; }
code { font-family: "SFMono-Regular", Consolas, monospace; font-size: 0.88em; background: #eee6da; padding: 1px 5px; border-radius: 4px; }
@media (max-width: 760px) {
  header.hero { grid-template-columns: 1fr; }
  main { padding: 24px 16px 60px; }
}
@media print {
  body { background: #fff; }
  main { max-width: none; padding: 0; }
  details { break-inside: avoid; }
  .card { break-inside: avoid; }
}
"""


def _e(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _metric(label: str, value: Any) -> str:
    return f'<div class="metric"><span>{_e(label)}</span><span>{_e(value)}</span></div>'


def _metrics(items: list[tuple[str, Any]]) -> str:
    return "".join(_metric(label, value) for label, value in items)


def _swatches(swatches: list[Any]) -> str:
    if not swatches:
        return '<p class="lede">No stable palette could be extracted.</p>'
    out = ['<div class="swatches">']
    for swatch in swatches:
        out.append(
            f'<div class="swatch"><div class="chip" style="background:{_e(swatch.hex)}"></div>'
            f'<div class="meta"><b>{_e(swatch.name)}</b>{_e(swatch.hex)} · {swatch.share * 100:.1f}%</div></div>'
        )
    out.append("</div>")
    return "".join(out)


def _evidence_table(items: list[Any]) -> str:
    if not items:
        return "<p>No evidence recorded for this module.</p>"
    rows = []
    for item in items:
        rows.append(
            "<tr>"
            f'<td><span class="badge {CATEGORY_CLASS.get(item.category, "inferred")}">{_e(item.category.value)}</span></td>'
            f"<td>{_e(item.claim)}</td>"
            f"<td>{_e(item.value if isinstance(item.value, (str, int, float)) or item.value is None else 'see analysis.json')}</td>"
            f"<td>{item.confidence:.2f}</td>"
            f"<td>{_e(item.source)}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr><th>Class</th><th>Claim</th><th>Value</th><th>Conf.</th><th>Source</th></tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table>"
    )


def render_html(analysis: AnalysisResult, loaded: LoadedImage) -> str:
    a = analysis
    sem = a.semantic
    preview = image_data_uri(loaded.thumbnail(1100), quality=84)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    grouped: dict[str, list[Any]] = defaultdict(list)
    for item in a.evidence:
        grouped[item.module or "other"].append(item)

    subject_card = _metrics(
        [
            ("Semantic subject", sem.main_subject if sem and sem.main_subject else "not supplied"),
            ("Subject area", f"{a.subject.area_share * 100:.1f}% of frame"),
            ("Placement", a.subject.placement),
            ("Faces detected", a.subject.face_count),
            ("Subject box", a.subject.primary_box or "not stable"),
            ("Semantic source", sem.source if sem else "deterministic only"),
        ]
    )

    composition_card = _metrics(
        [
            ("Framing", a.composition.framing),
            ("Rule of thirds", a.composition.rule_of_thirds),
            ("Symmetry", f"{a.composition.symmetry} ({a.composition.symmetry_score:.2f})"),
            ("Negative space", f"{a.composition.negative_space * 100:.1f}%"),
            ("Balance", a.composition.balance),
            ("Horizon", a.composition.horizon or "n/a"),
            ("Depth layers", a.composition.depth_layers),
        ]
    )

    camera_card = _metrics(
        [
            ("Angle", a.camera.angle),
            ("Height", a.camera.camera_height),
            ("Perspective", a.camera.perspective),
            ("Apparent lens", a.camera.apparent_focal_length),
            ("EXIF focal length", f"{a.camera.focal_length_35mm_exif} mm" if a.camera.focal_length_35mm_exif else "not available"),
            ("Depth of field", a.camera.depth_of_field),
            ("Focus plane", a.camera.focus_plane),
            ("Roll", f"{a.camera.roll_degrees:.1f}°"),
        ]
    )

    lighting_card = _metrics(
        [
            ("Key direction", a.lighting.key_light_direction),
            ("Quality", a.lighting.light_quality),
            ("Contrast", a.lighting.contrast_ratio),
            ("Fill", a.lighting.fill),
            ("Rim light", a.lighting.rim_light),
            ("Shadow direction", a.lighting.shadow_direction),
            ("Shadow softness", a.lighting.shadow_softness),
            ("Temperature", a.lighting.color_temperature),
            ("Clipped highlights", f"{a.lighting.clipped_highlights_pct:.2f}%"),
            ("Clipped shadows", f"{a.lighting.clipped_shadows_pct:.2f}%"),
        ]
    )

    color_card = _metrics(
        [
            ("Saturation", f"{a.colors.saturation:.2f}"),
            ("Contrast", f"{a.colors.contrast:.2f}"),
            ("Brightness", f"{a.colors.brightness:.2f}"),
            ("Dynamic range", f"{a.colors.dynamic_range:.2f}"),
            ("White balance", a.colors.white_balance),
            ("Temperature", a.colors.color_temperature),
            ("Grading", a.colors.grading_style),
            ("Tonal style", a.colors.tonal_style),
            ("Shadow tint", a.colors.shadow_tint),
            ("Highlight tint", a.colors.highlight_tint),
        ]
    )

    background_card = _metrics(
        [
            ("Environment", a.background.environment or "not described"),
            ("Texture", a.background.texture),
            ("Complexity", a.background.complexity),
            ("Depth", a.background.depth),
            ("Gradient", a.background.gradient),
            ("Separation", a.background.separation),
            ("Blur", f"{a.background.blur:.2f}"),
        ]
    )

    quality_card = _metrics(
        [
            ("Sharpness", f"{a.quality.sharpness} ({a.quality.sharpness_score:.2f})"),
            ("Noise", a.quality.noise),
            ("Grain", a.quality.grain),
            ("Compression", a.quality.compression_artifacts),
            ("Motion blur", a.quality.motion_blur),
            ("Depth blur", a.quality.depth_blur),
            ("Resolution class", a.quality.resolution_class),
            ("Overall", a.quality.overall),
        ]
    )

    style_card = _metrics(
        [
            ("Primary", a.style.primary),
            ("Confidence", f"{a.style.confidence:.2f}"),
            ("Alternatives", ", ".join(a.style.alternatives) or "none"),
            ("Mood", a.style.mood or (sem.mood if sem and sem.mood else "not stated")),
            ("Cues", "; ".join(a.style.cues) or "none"),
        ]
    )

    prompt_sections = "".join(
        f"<details><summary>{_e(name.replace('_', ' ').title())}</summary><p>{_e(text)}</p></details>"
        for name, text in a.prompt.sections.items()
    )

    contradictions = ""
    if a.contradictions:
        contradictions = (
            '<section class="card"><h2>Contradictions <span class="tag">kept visible, not hidden</span></h2>'
            "<table><thead><tr><th>Topic</th><th>Conflict</th><th>Resolution</th><th>Severity</th></tr></thead><tbody>"
            + "".join(
                f"<tr><td>{_e(c.topic)}</td><td>{_e(c.detail)}</td><td>{_e(c.resolution)}</td><td>{_e(c.severity)}</td></tr>"
                for c in a.contradictions
            )
            + "</tbody></table></section>"
        )

    uncertainty_list = "".join(f"<li>{_e(item)}</li>" for item in a.uncertainties)
    limitation_list = "".join(f"<li>{_e(item)}</li>" for item in a.limitations)

    evidence_details = "".join(
        f"<details><summary>{_e(module)} — {len(items)} claim{'s' if len(items) != 1 else ''}</summary>"
        f"{_evidence_table(items)}</details>"
        for module, items in sorted(grouped.items())
    )

    knowledge_rows = "".join(
        f"<tr><td>{_e(ref.category)}</td><td>{_e(ref.title)}</td><td>{ref.score:.3f}</td></tr>"
        for ref in a.knowledge
    )
    knowledge_card = ""
    if knowledge_rows:
        knowledge_card = (
            '<section class="card"><h2>Knowledge references</h2>'
            "<table><thead><tr><th>Category</th><th>Document</th><th>Score</th></tr></thead><tbody>"
            + knowledge_rows
            + "</tbody></table></section>"
        )

    exif = a.metadata.exif
    metadata_rows = _metrics(
        [
            ("File", a.source.filename),
            ("Format", a.source.format),
            ("Dimensions", f"{a.source.width} × {a.source.height}"),
            ("Analysis copy", f"{a.source.analysis_width} × {a.source.analysis_height}"),
            ("File size", human_bytes(a.source.file_size_bytes)),
            ("SHA-256", a.source.sha256[:24] + "…"),
            ("EXIF", "present" if a.metadata.exif_present else "absent"),
            ("ICC profile", "present" if a.metadata.icc_profile_present else "absent"),
            ("GPS", "present (redacted)" if a.metadata.gps_present else "absent"),
            ("Camera", " ".join(x for x in [exif.make, exif.model] if x) or "not recorded"),
            ("Lens", exif.lens or "not recorded"),
            ("Exposure", exif.exposure_time or "not recorded"),
            ("Aperture", f"f/{exif.f_number:g}" if exif.f_number else "not recorded"),
            ("ISO", exif.iso or "not recorded"),
        ]
    )

    semantic_block = ""
    if sem:
        rows = [
            ("Main subject", sem.main_subject),
            ("Appearance", sem.subject_appearance),
            ("Pose / action", sem.subject_pose),
            ("Clothing / accessories", sem.clothing_accessories),
            ("Secondary subjects", ", ".join(sem.secondary_subjects)),
            ("Object relationships", sem.objects_relationships),
            ("Scene", sem.scene_description),
            ("Background objects", ", ".join(sem.background_objects)),
            ("Materials", sem.materials_textures),
            ("Text / logos", sem.text_or_logos),
            ("Mood", sem.mood),
            ("Reader", sem.source),
        ]
        semantic_block = (
            '<section class="card"><h2>Subject and scene <span class="tag">semantic reader</span></h2>'
            + _metrics([(label, value or "—") for label, value in rows])
            + "</section>"
        )
    else:
        semantic_block = (
            '<section class="card"><h2>Subject and scene <span class="tag">semantic reader unavailable</span></h2>'
            "<p>The deterministic engine does not invent identity, pose, materials or scene context. "
            "Run <code>rip-image review</code> or configure a vision provider to add a sighted description.</p></section>"
        )

    score = a.prompt.quality.score
    score_class = "observed" if score >= 85 else ("inferred" if score >= 70 else "uncertain")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(a.source.filename)} — RIP Image report</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header class="hero">
  <div>
    <div class="kicker">RIP Image · evidence-based reconstruction</div>
    <h1>{_e(a.source.filename)}</h1>
    <p class="lede">{_e(sem.main_subject if sem and sem.main_subject else 'A measured reconstruction dossier for the reference image. Semantic subject description was not supplied, so identity is left to the reference.')}</p>
    <p><span class="badge {score_class}">prompt {score}/100</span>
       <span class="badge inferred">{_e(a.style.primary)}</span>
       <span class="badge observed">{_e(a.metadata.aspect_ratio)} {_e(a.metadata.orientation)}</span></p>
    <p class="lede">Generated {_e(generated)} · schema {_e(a.schema_version)} · {len(a.evidence)} evidence claims · {len(a.contradictions)} contradictions</p>
  </div>
  <div class="preview"><img src="{preview}" alt="Reference image preview"></div>
</header>

<section class="card" style="margin-bottom:18px">
  <h2>Reconstruction prompt <span class="tag">model-independent</span></h2>
  {f'<p><strong>Requested extra features:</strong> {_e(a.prompt.extra_features)}</p>' if a.prompt.extra_features else ''}
  <div class="prompt-box">{_e(a.prompt.universal.rstrip())}</div>
  <h3>Negative prompt</h3>
  <div class="prompt-box negative">{_e(a.prompt.negative.rstrip())}</div>
</section>

<section class="card" style="margin-bottom:18px">
  <h2>Prompt coverage <span class="tag">{score}/100</span></h2>
  <div class="score">{score}<small>/100</small></div>
  <p>{'All required prompt areas are covered.' if a.prompt.quality.passed else 'This prompt needs review before use.'}</p>
  <div class="grid">
    <div>{''.join(f'<div class="metric"><span>{_e(k.replace("_", " ").title())}</span><span>{"covered" if v else "missing"}</span></div>' for k, v in a.prompt.quality.coverage.items())}</div>
    <div>{''.join(f'<li>{_e(i)}</li>' for i in a.prompt.quality.issues) or '<p>No blocking issues.</p>'}{''.join(f'<li>{_e(w)}</li>' for w in a.prompt.quality.warnings)}</div>
  </div>
  <details><summary>Prompt sections</summary>{prompt_sections}</details>
</section>

<div class="grid">
  {semantic_block}
  <section class="card"><h2>Composition <span class="tag">measured</span></h2>{composition_card}</section>
  <section class="card"><h2>Camera <span class="tag">estimated</span></h2>{camera_card}</section>
  <section class="card"><h2>Lighting <span class="tag">measured</span></h2>{lighting_card}</section>
  <section class="card"><h2>Colour <span class="tag">measured</span></h2>{color_card}{_swatches(a.colors.dominant_colors)}{_swatches(a.colors.secondary_colors + a.colors.accent_colors)}</section>
  <section class="card"><h2>Background <span class="tag">measured</span></h2>{background_card}</section>
  <section class="card"><h2>Image quality <span class="tag">measured</span></h2>{quality_card}</section>
  <section class="card"><h2>Style <span class="tag">heuristic</span></h2>{style_card}</section>
  <section class="card"><h2>Source and metadata</h2>{metadata_rows}</section>
  {knowledge_card}
</div>

{contradictions}

<section class="card" style="margin-top:18px">
  <h2>Uncertainties</h2><ul>{uncertainty_list}</ul>
  <h3>Limitations</h3><ul>{limitation_list}</ul>
</section>

<section class="card" style="margin-top:18px">
  <h2>Evidence ledger <span class="tag">observed / inferred / uncertain</span></h2>
  {evidence_details}
</section>

<footer>
  <p><strong>Evidence rule.</strong> Observed means measured or directly visible. Inferred means a reading supported by evidence.
  Uncertain means the image cannot settle the question. Estimates are never presented as facts.</p>
  <p>Full machine-readable ledger: <code>analysis.json</code>. Reference asset: <code>assets/reference.png</code>.
  Markdown dossier: <code>IMAGE.md</code>. Prompts: <code>image_prompt.txt</code> and <code>negative_prompt.txt</code>.</p>
</footer>
</main>
</body>
</html>
"""
