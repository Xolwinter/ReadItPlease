#!/usr/bin/env python3
"""
Block Template: Single-responsibility CLI program that can be chained via pipes.

Design goals:
- Do exactly one transformation.
- Read from stdin by default (or --input file).
- Write to stdout by default (or --output file).
- Fail fast with clear errors and non-zero exit codes.

Usage examples:
  # Pipe usage (recommended for chaining)
  cat input.txt | python blocks/block_template.py --mode upper > output.txt

  # File I/O usage
  python blocks/block_template.py --input input.txt --output output.txt --mode upper

Replace the `transform` function with your block's logic.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from typing import Optional, TextIO


@dataclass
class Config:
    input_path: Optional[str]
    output_path: Optional[str]
    mode: str
    fail_on_empty: bool


def parse_args(argv: Optional[list[str]] = None) -> Config:
    parser = argparse.ArgumentParser(
        description="Single-responsibility block that transforms text",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--input",
        dest="input_path",
        default=None,
        help="Path to input file. Omit to read from stdin.",
    )
    parser.add_argument(
        "--output",
        dest="output_path",
        default=None,
        help="Path to output file. Omit to write to stdout.",
    )
    parser.add_argument(
        "--mode",
        choices=["upper", "lower", "title"],
        default="upper",
        help="Example transformation mode. Replace with your block's options.",
    )
    parser.add_argument(
        "--fail-on-empty",
        action="store_true",
        help="Exit with error if the input is empty.",
    )

    args = parser.parse_args(argv)
    return Config(
        input_path=args.input_path,
        output_path=args.output_path,
        mode=args.mode,
        fail_on_empty=bool(args.fail_on_empty),
    )


def open_input_stream(config: Config) -> TextIO:
    if config.input_path:
        return open(config.input_path, "r", encoding="utf-8")
    # Rely on sys.stdin; ensure it's not closed
    return sys.stdin


def open_output_stream(config: Config) -> TextIO:
    if config.output_path:
        return open(config.output_path, "w", encoding="utf-8")
    # Rely on sys.stdout
    return sys.stdout


def transform(line: str, mode: str) -> str:
    """Replace with your block's business logic.

    The function is intentionally simple and stateless so it can be
    reused/tested easily. Keep the transformation side-effect free.
    """
    if mode == "upper":
        return line.upper()
    if mode == "lower":
        return line.lower()
    if mode == "title":
        return line.title()
    # Defensive default; argparse enforces valid modes, so this shouldn't happen
    raise ValueError(f"Unsupported mode: {mode}")


def run(config: Config) -> int:
    # Use context managers only when opening files; avoid closing stdin/stdout explicitly
    input_stream = open_input_stream(config)
    output_stream = open_output_stream(config)

    try:
        processed_any = False
        for raw_line in input_stream:
            processed_any = True
            # Preserve line endings; transform returns a string with same newline handling
            # Here we keep the trailing newline behavior by not stripping
            transformed = transform(raw_line, config.mode)
            output_stream.write(transformed)

        if config.fail_on_empty and not processed_any:
            print("Error: Input is empty.", file=sys.stderr)
            return 2

        # Flush to ensure data is written in pipelines
        try:
            output_stream.flush()
        except Exception:
            # Some stdout sinks may not support flush reliably; ignore
            pass

        return 0
    finally:
        # Close only if we opened files; don't close stdio
        if input_stream is not sys.stdin:
            input_stream.close()
        if output_stream is not sys.stdout:
            output_stream.close()


def main() -> None:
    config = parse_args()
    try:
        rc = run(config)
    except BrokenPipeError:
        # Common when piping to tools like `head`; adopt Unix convention
        # to exit silently with success when downstream closes early.
        # Avoid writing to stderr after a broken pipe.
        try:
            sys.stdout.close()
        except Exception:
            pass
        sys.exit(0)
    except Exception as exc:  # Fail fast with clear message
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    sys.exit(rc)


if __name__ == "__main__":
    main()


