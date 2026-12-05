"""Command-line interface for REA Image."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Sequence

from . import __version__
from .analysis.pipeline import AnalysisRun, analyse_image
from .errors import InputError, ReaImageError
from .export.markdown import render_markdown
from .export.writers import analysis_dict, export_bundle
from .knowledge.retrieval import KnowledgeBase, ingest_file, write_index
from .providers.base import normalize_semantic
from .review import apply_review, create_review_pack, load_answers
from .util import dumps, load_env_file, read_json, setup_logging

EPILOG = """examples:
  rea-image analyse image.png
  rea-image analyse image.png -o out --format json
  rea-image prompt image.png --negative
  rea-image prompt image.png -o out --adapt midjourney
  rea-image export image.png --format txt -o out
  rea-image review image.png -o out
  rea-image apply-review image.png -o out
  rea-image knowledge --stats
  rea-image knowledge --search "soft window light portrait"
  rea-image knowledge --ingest notes.pdf --category lighting
  rea-image mcp
"""


def _add_logging(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--verbose", action="store_true", help="show debug logging")
    parser.add_argument("--quiet", action="store_true", help="only show warnings and errors")


def _semantic_from_file(path: str | Path | None) -> dict[str, Any] | None:
    if not path:
        return None
    answers = Path(path).expanduser()
    if not answers.is_file():
        raise InputError(f"semantic file not found: {answers}")
    try:
        data = read_json(answers)
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read semantic JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError("semantic JSON must be an object")
    if isinstance(data.get("semantic"), dict):
        data = data["semantic"]
    data = {key: value for key, value in data.items() if not str(key).startswith("_")}
    try:
        return normalize_semantic(data, source="supplied_json").model_dump(mode="json")
    except (TypeError, ValueError) as exc:
        raise InputError(f"semantic JSON is not usable: {exc}") from exc


def _add_extra_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--extra", help="extra features to add to the prompt")
    parser.add_argument(
        "--mode",
        choices=["text", "reference"],
        default="text",
        help="text (default) writes a standalone prompt to remake the image; reference keeps reference-image instructions",
    )
    parser.add_argument(
        "--ask-extra",
        action="store_true",
        help="ask whether to add extra features before generating the prompt",
    )
    parser.add_argument(
        "--no-ask",
        action="store_true",
        help="never prompt interactively for extra features",
    )


def _resolve_extra_features(args: argparse.Namespace) -> str | None:
    explicit = getattr(args, "extra", None)
    if explicit is not None:
        return explicit.strip() or None
    if getattr(args, "no_ask", False):
        return None
    ask_flag = getattr(args, "ask_extra", False)
    interactive = sys.stdin.isatty() and getattr(args, "format", "text") == "text" and not getattr(args, "quiet", False)
    if not ask_flag and not interactive:
        return None
    try:
        answer = input("Would you like to add extra features in the image? [y/N]: ").strip().lower()
    except EOFError:
        return None
    if answer in ("y", "yes"):
        try:
            details = input("Describe the extra features to add: ").strip()
        except EOFError:
            return None
        return details or None
    return None


def _run(args: argparse.Namespace, *, prompt_for_extra: bool = True) -> AnalysisRun:
    semantic = _semantic_from_file(getattr(args, "semantic", None))
    use_provider: bool | None = None
    if getattr(args, "no_vlm", False):
        use_provider = False
    elif getattr(args, "vlm", False):
        use_provider = True
    extra_features = _resolve_extra_features(args) if prompt_for_extra else None
    return analyse_image(
        args.image,
        max_side=args.max_side,
        semantic=semantic,
        use_provider=use_provider,
        knowledge=not getattr(args, "no_knowledge", False),
        extra_features=extra_features,
        prompt_mode=getattr(args, "mode", "text"),
    )


def _print_json(data: Any) -> None:
    print(dumps(data))


def _summary(run: AnalysisRun) -> str:
    a = run.analysis
    lines = [
        f"File        {a.source.filename}",
        f"Frame       {a.metadata.width} x {a.metadata.height} px ({a.metadata.aspect_ratio} {a.metadata.orientation})",
        f"Style       {a.style.primary} (confidence {a.style.confidence:.2f})",
        f"Subject     {a.semantic.main_subject if a.semantic and a.semantic.main_subject else 'not described semantically'}",
        f"Composition {a.composition.framing}; {a.composition.rule_of_thirds}",
        f"Camera      {a.camera.angle}; {a.camera.apparent_focal_length}",
        f"Lighting    {a.lighting.key_light_direction}; {a.lighting.light_quality}",
        f"Palette     {', '.join(f'{s.name} {s.hex}' for s in a.colors.dominant_colors[:4]) or 'n/a'}",
        f"Quality     {a.quality.sharpness}; {a.quality.noise}",
        f"Prompt      {a.prompt.quality.score}/100 ({'pass' if a.prompt.quality.passed else 'review needed'})",
        f"Evidence    {len(a.evidence)} claims, {len(a.contradictions)} contradictions, {len(a.uncertainties)} uncertainties",
    ]
    if a.provider.status != "skipped":
        lines.append(f"Provider    {a.provider.status}" + (f" ({a.provider.model})" if a.provider.model else ""))
    return "\n".join(lines)


def _output_command(args: argparse.Namespace, run: AnalysisRun) -> str:
    parts = ["rea-image", args.command, f'"{Path(args.image).name}"', "-o", f'"{args.output}"']
    if getattr(args, "semantic", None):
        parts.extend(["--semantic", f'"{args.semantic}"'])
    return " ".join(parts)


def _export_or_none(args: argparse.Namespace, run: AnalysisRun):
    if not getattr(args, "output", None):
        return None
    return export_bundle(
        run,
        args.output,
        overwrite=getattr(args, "overwrite", False),
        command=_output_command(args, run),
    )


def cmd_analyse(args: argparse.Namespace) -> int:
    run = _run(args)
    result = _export_or_none(args, run)
    if args.format == "json":
        _print_json(analysis_dict(run.analysis))
    elif args.format == "markdown":
        print(render_markdown(run.analysis, command=_output_command(args, run) if args.output else None))
    else:
        print(_summary(run))
        if result:
            print("")
            print(f"Output      {result.output_dir}")
            for label, path in (
                ("Prompt", result.prompt_txt),
                ("Negative", result.negative_txt),
                ("Dossier", result.markdown),
                ("Report", result.report),
                ("Analysis", result.analysis_json),
                ("Reference", result.reference),
            ):
                if path:
                    print(f"{label:<12}{path}")
        else:
            print("")
            print("Reconstruction prompt")
            print("--------------------")
            print(run.analysis.prompt.universal.rstrip())
            print("")
            print(f"Pass -o <dir> to write image_prompt.txt, negative_prompt.txt, IMAGE.md, analysis.json, report.html, evidence/ and assets/.")
    return 0


def cmd_prompt(args: argparse.Namespace) -> int:
    run = _run(args)
    result = _export_or_none(args, run)
    prompt = run.analysis.prompt
    if args.format == "json":
        _print_json(
            {
                "ok": True,
                "universal": prompt.universal,
                "negative": prompt.negative,
                "sections": prompt.sections,
                "adaptations": prompt.adaptations,
                "quality": prompt.quality.model_dump(mode="json"),
                "output": str(result.output_dir) if result else None,
            }
        )
        return 0
    if args.format == "markdown":
        print("# Reconstruction prompt\n")
        print("```text")
        print(prompt.universal.rstrip())
        print("```")
        print("\n## Negative prompt\n")
        print("```text")
        print(prompt.negative.rstrip())
        print("```")
        return 0

    if args.adapt:
        print(prompt.adaptations[args.adapt].rstrip())
    elif args.negative:
        print(prompt.negative.rstrip())
    else:
        print(prompt.universal.rstrip())
    if result:
        print("", file=sys.stderr)
        print(f"wrote {result.prompt_txt} and {result.negative_txt}", file=sys.stderr)
    if not prompt.quality.passed:
        print(
            f"prompt quality {prompt.quality.score}/100: " + "; ".join(prompt.quality.issues[:4]),
            file=sys.stderr,
        )
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    run = _run(args)
    output = Path(args.output).expanduser() if args.output else Path(args.image).expanduser().parent / f"{Path(args.image).stem}-rea-image"
    args.output = str(output)
    result = export_bundle(
        run,
        output,
        overwrite=args.overwrite,
        command=_output_command(args, run),
    )
    if args.format == "json":
        _print_json(analysis_dict(run.analysis))
    elif args.format == "markdown":
        print(render_markdown(run.analysis, command=_output_command(args, run)))
    elif args.format == "html":
        print(result.report)
    elif args.format == "txt":
        print(result.prompt_txt)
    else:
        print(f"exported to {result.output_dir}")
    print("", file=sys.stderr)
    print(f"wrote {len(result.files)} files to {result.output_dir}", file=sys.stderr)
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    run = _run(args, prompt_for_extra=False)
    result = export_bundle(
        run,
        args.output,
        overwrite=args.overwrite,
        command=_output_command(args, run),
    )
    pack = create_review_pack(run, args.output, overwrite=args.overwrite)
    print(_summary(run))
    print("")
    print(f"Export      {result.output_dir}")
    print(f"Tasks       {pack.tasks}")
    print(f"Answers     {pack.answers}")
    print(f"Overview    {pack.overview}")
    print(f"Grid        {pack.grid}")
    if pack.subject_crop:
        print(f"Crop        {pack.subject_crop}")
    print("")
    print("Fill review_answers.json, then run:")
    print(f'  rea-image apply-review "{Path(args.image).name}" -o "{args.output}"')
    return 0


def cmd_apply_review(args: argparse.Namespace) -> int:
    answers = Path(args.answers).expanduser() if args.answers else Path(args.output).expanduser() / "review" / "review_answers.json"
    extra_features = _resolve_extra_features(args)
    run, result = apply_review(
        args.image,
        args.output,
        answers_path=answers,
        max_side=args.max_side,
        overwrite=not args.no_overwrite,
        extra_features=extra_features,
        prompt_mode=getattr(args, "mode", "text"),
    )
    print(_summary(run))
    print("")
    print(f"Applied     {answers}")
    print(f"Export      {result.output_dir}")
    print(f"Prompt      {result.prompt_txt}")
    print(f"Dossier     {result.markdown}")
    print(f"Report      {result.report}")
    return 0


def cmd_knowledge(args: argparse.Namespace) -> int:
    if args.ingest:
        try:
            target = ingest_file(Path(args.ingest), KnowledgeBase(user_root=Path(args.user_dir) if args.user_dir else None).user_root, args.category or "general")
        except (OSError, RuntimeError, ValueError) as exc:
            raise InputError(f"cannot ingest {args.ingest}: {exc}") from exc
        print(f"ingested {args.ingest} -> {target}")
        return 0
    if args.index:
        path = write_index(Path(args.user_dir) if args.user_dir else None)
        print(path)
        return 0

    kb = KnowledgeBase(user_root=Path(args.user_dir) if args.user_dir else None)
    if args.search:
        refs = kb.search(args.search, limit=args.limit, category=args.category)
        if args.format == "json":
            _print_json([ref.model_dump(mode="json") for ref in refs])
        else:
            for ref in refs:
                print(f"{ref.score:.3f}  [{ref.category}] {ref.title}")
                print(f"       {ref.path}")
                print(f"       {ref.snippet}")
            if not refs:
                print("no matching knowledge chunks")
        return 0

    stats = kb.stats()
    if args.format == "json":
        _print_json(stats)
    else:
        print(f"Built-in knowledge: {stats['builtin_root']}")
        print(f"User knowledge:     {stats['user_root']}")
        print(f"Documents:          {stats['documents']}")
        print(f"Chunks:             {stats['chunks']}")
        print("Categories:")
        for name, count in stats["categories"].items():
            print(f"  {name:<18} {count}")
        print("")
        print("Add sources with: rea-image knowledge --ingest <file.pdf|md|txt> --category <category>")
    return 0


def cmd_mcp(args: argparse.Namespace) -> int:
    from .mcp_server import main as mcp_main

    return mcp_main()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rea-image",
        description="Evidence-based image reverse engineering and model-independent prompt reconstruction.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"rea-image {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    analyse = sub.add_parser("analyse", aliases=["analyze"], help="analyse an image and optionally export the dossier")
    analyse.add_argument("image", help="path to a supported image")
    analyse.add_argument("-o", "--output", help="directory for the full artefact tree")
    analyse.add_argument("--format", choices=["text", "json", "markdown"], default="text", help="stdout format")
    analyse.add_argument("--max-side", type=int, default=1600, help="analysis copy long side (default 1600)")
    analyse.add_argument("--semantic", help="JSON file with a semantic description")
    analyse.add_argument("--vlm", action="store_true", help="force the configured vision provider")
    analyse.add_argument("--no-vlm", action="store_true", help="never call a vision provider")
    analyse.add_argument("--no-knowledge", action="store_true", help="skip knowledge retrieval")
    analyse.add_argument("--overwrite", action="store_true", help="replace existing output files")
    _add_extra_args(analyse)
    _add_logging(analyse)
    analyse.set_defaults(func=cmd_analyse)

    prompt = sub.add_parser("prompt", help="generate the universal reconstruction prompt")
    prompt.add_argument("image", help="path to a supported image")
    prompt.add_argument("-o", "--output", help="also export the full artefact tree")
    prompt.add_argument("--format", choices=["text", "json", "markdown"], default="text", help="stdout format")
    prompt.add_argument("--negative", action="store_true", help="print the negative prompt instead")
    prompt.add_argument("--adapt", choices=["midjourney", "stable_diffusion", "flux_dalle_gemini", "concise"], help="print a model adaptation")
    prompt.add_argument("--max-side", type=int, default=1600)
    prompt.add_argument("--semantic", help="JSON file with a semantic description")
    prompt.add_argument("--vlm", action="store_true")
    prompt.add_argument("--no-vlm", action="store_true")
    prompt.add_argument("--no-knowledge", action="store_true")
    prompt.add_argument("--overwrite", action="store_true")
    _add_extra_args(prompt)
    _add_logging(prompt)
    prompt.set_defaults(func=cmd_prompt)

    export = sub.add_parser("export", help="export the full artefact tree")
    export.add_argument("image", help="path to a supported image")
    export.add_argument("-o", "--output", help="output directory (default <image>-rea-image)")
    export.add_argument("--format", choices=["txt", "json", "markdown", "html", "summary"], default="summary", help="what to print after export")
    export.add_argument("--max-side", type=int, default=1600)
    export.add_argument("--semantic", help="JSON file with a semantic description")
    export.add_argument("--vlm", action="store_true")
    export.add_argument("--no-vlm", action="store_true")
    export.add_argument("--no-knowledge", action="store_true")
    export.add_argument("--overwrite", action="store_true")
    _add_extra_args(export)
    _add_logging(export)
    export.set_defaults(func=cmd_export)

    review = sub.add_parser("review", help="create an agent semantic-review pack")
    review.add_argument("image", help="path to a supported image")
    review.add_argument("-o", "--output", required=True, help="output directory")
    review.add_argument("--max-side", type=int, default=1600)
    review.add_argument("--semantic", help="optional existing semantic description")
    review.add_argument("--vlm", action="store_true")
    review.add_argument("--no-vlm", action="store_true")
    review.add_argument("--no-knowledge", action="store_true")
    review.add_argument("--overwrite", action="store_true")
    _add_logging(review)
    review.set_defaults(func=cmd_review)

    apply_parser = sub.add_parser("apply-review", help="apply review answers and regenerate exports")
    apply_parser.add_argument("image", help="path to the same image")
    apply_parser.add_argument("-o", "--output", required=True, help="output directory containing review/")
    apply_parser.add_argument("--answers", help="answer file (default <output>/review/review_answers.json)")
    apply_parser.add_argument("--max-side", type=int, default=1600)
    apply_parser.add_argument("--no-overwrite", action="store_true", help="refuse to replace generated files")
    _add_extra_args(apply_parser)
    _add_logging(apply_parser)
    apply_parser.set_defaults(func=cmd_apply_review)

    knowledge = sub.add_parser("knowledge", help="inspect, search or extend the knowledge base")
    knowledge.add_argument("--stats", action="store_true", help="show document and chunk counts (default)")
    knowledge.add_argument("--search", metavar="QUERY", help="search built-in and user knowledge")
    knowledge.add_argument("--category", help="restrict search or set the ingest category")
    knowledge.add_argument("--limit", type=int, default=5, help="maximum search results")
    knowledge.add_argument("--ingest", metavar="FILE", help="ingest a PDF, Markdown or text source")
    knowledge.add_argument("--index", action="store_true", help="write a JSON index of all chunks")
    knowledge.add_argument("--user-dir", help="user knowledge root (default ./knowledge or REA_IMAGE_KNOWLEDGE_DIR)")
    knowledge.add_argument("--format", choices=["text", "json"], default="text")
    _add_logging(knowledge)
    knowledge.set_defaults(func=cmd_knowledge)

    mcp = sub.add_parser("mcp", help="run the MCP server over stdio")
    _add_logging(mcp)
    mcp.set_defaults(func=cmd_mcp)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    load_env_file(Path.cwd() / ".env")
    setup_logging(verbose=getattr(args, "verbose", False), quiet=getattr(args, "quiet", False))
    json_mode = getattr(args, "format", None) == "json"
    try:
        return int(args.func(args) or 0)
    except ReaImageError as exc:
        if json_mode:
            _print_json(exc.as_dict())
        print(f"error: {exc.message}", file=sys.stderr)
        return exc.exit_code
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    except Exception as exc:  # noqa: BLE001 - CLI boundary must not leak a traceback by default
        if getattr(args, "verbose", False):
            raise
        if json_mode:
            _print_json({"ok": False, "code": "internal_error", "error": str(exc)})
        print(f"error: unexpected failure: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
