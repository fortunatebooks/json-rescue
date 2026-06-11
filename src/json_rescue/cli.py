"""Command-line interface for json-rescue."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

from . import __version__
from .repair import parse_jsonish


def _read_input(path: Optional[str]) -> str:
    if path and path != "-":
        return Path(path).read_text(encoding="utf-8")
    return sys.stdin.read()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="json-rescue",
        description="Extract and repair JSON-ish payloads from LLM responses.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Input file. Reads stdin when omitted or set to '-'.",
    )
    parser.add_argument("--out", "-o", help="Write parsed JSON to this file instead of stdout.")
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print output JSON with two spaces.",
    )
    parser.add_argument("--strict", action="store_true", help="Reject ambiguous syntax repairs.")
    parser.add_argument(
        "--expect",
        choices=["object", "array", "string", "number", "boolean", "null", "any"],
        default="any",
        help="Expected top-level JSON type. Defaults to any JSON value.",
    )
    parser.add_argument(
        "--metadata",
        action="store_true",
        help="Print the full JsonRescueResult metadata instead of only the parsed value.",
    )
    parser.add_argument("--version", action="version", version=f"json-rescue {__version__}")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    raw = _read_input(args.input)
    expect = () if args.expect == "any" else (args.expect,)
    result = parse_jsonish(raw, strict=args.strict, expect=expect)

    if not result.ok:
        print(f"json-rescue: {result.error}", file=sys.stderr)
        return 1

    output_value = result.to_dict() if args.metadata else result.value
    rendered = json.dumps(
        output_value,
        ensure_ascii=False,
        indent=2 if args.pretty or args.metadata else None,
        separators=None if args.pretty or args.metadata else (",", ":"),
    )
    if args.out:
        Path(args.out).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
