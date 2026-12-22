"""Command-line interface for Agent Evaluation Harness (`aeh`).

Exit codes:
  0 — Evaluation completed (and in ``--strict`` mode, all traces are ``reviewable``).
  1 — ``--strict`` mode failed because one or more traces are not ``reviewable``.
  2 — Input, usage, or file-loading error (missing file, malformed JSON, empty suite).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .evaluator import evaluate_trace
from .loader import SUPPORTED_EXTENSIONS, TraceLoadError, discover_traces, load_trace
from .report import render_json, render_single_markdown, render_suite_markdown


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
        print(f"Wrote report to {out}", file=sys.stderr)
    else:
        sys.stdout.write(text)


def cmd_check(args: argparse.Namespace) -> int:
    result = evaluate_trace(load_trace(args.path))
    text = render_json(result) if args.format == "json" else render_single_markdown(result)
    _emit(text, args.out)
    if args.strict and result.verdict != "reviewable":
        return 1
    return 0


def cmd_suite(args: argparse.Namespace) -> int:
    paths = discover_traces(args.path)
    if not paths:
        exts = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise TraceLoadError(f"No supported trace files ({exts}) found in: {args.path}")
    results = [evaluate_trace(load_trace(p)) for p in paths]
    text = (
        render_json(results)
        if args.format == "json"
        else render_suite_markdown(results, target=args.path)
    )
    _emit(text, args.out)
    if args.strict and any(r.verdict != "reviewable" for r in results):
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aeh",
        description="Agent Evaluation Harness — audit agent traces for reviewability and evidence.",
    )
    parser.add_argument("--version", action="version", version=f"aeh {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    check_p = sub.add_parser("check", help="Evaluate a single trace file (.txt, .md, .json)")
    check_p.add_argument("path", help="Path to the trace file")
    check_p.add_argument("--format", choices=["md", "json"], default="md")
    check_p.add_argument("-o", "--out", help="Write report to a file instead of stdout")
    check_p.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 unless verdict is 'reviewable'",
    )
    check_p.set_defaults(func=cmd_check)

    suite_p = sub.add_parser("suite", help="Evaluate all traces in a directory")
    suite_p.add_argument("path", help="Directory containing trace files")
    suite_p.add_argument("--format", choices=["md", "json"], default="md")
    suite_p.add_argument("-o", "--out", help="Write report to a file instead of stdout")
    suite_p.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 1 if any trace is not 'reviewable'",
    )
    suite_p.set_defaults(func=cmd_suite)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, TraceLoadError) as exc:
        print(f"aeh: error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
