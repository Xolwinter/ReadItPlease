#!/usr/bin/env python3
"""
Verify that incoming paths (from stdin) are actual images and optionally
that they match an allowed set of formats. Emits valid paths (one per line)
or JSONL with results when --format jsonl.

Input (stdin): newline-separated file paths (or JSONL with field `path` when --input-format jsonl)
Output (stdout): newline-separated valid paths (default) or JSONL
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional

try:
    from PIL import Image  # type: ignore
except Exception:  # Pillow not installed
    Image = None  # type: ignore


@dataclass
class Config:
    allow_formats: Optional[set[str]]
    strict_open: bool
    input_format: str  # lines|jsonl
    output_format: str  # lines|jsonl


def parse_args(argv: Optional[List[str]] = None) -> Config:
    parser = argparse.ArgumentParser(
        description="Verify file paths are images with optional format allowlist",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--allow",
        default="jpeg,png,webp,gif,bmp,tiff",
        help="Comma-separated formats to allow (Pillow format names). Empty to allow all.",
    )
    parser.add_argument(
        "--strict-open",
        action="store_true",
        help="Treat failures to open/verify as errors; otherwise they are skipped.",
    )
    parser.add_argument(
        "--input-format",
        choices=["lines", "jsonl"],
        default="lines",
        help="Input format from previous block.",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=["lines", "jsonl"],
        default="lines",
        help="Output format.",
    )

    args = parser.parse_args(argv)
    allow = {a.strip().upper() for a in args.allow.split(",") if a.strip()} or None
    return Config(
        allow_formats=allow,
        strict_open=bool(args.strict_open),
        input_format=args.input_format,
        output_format=args.output_format,
    )


def read_paths(config: Config) -> Iterable[Path]:
    for line in sys.stdin:
        line = line.rstrip("\n")
        if not line:
            continue
        if config.input_format == "jsonl":
            try:
                obj = json.loads(line)
                value = obj.get("path")
                if not value:
                    continue
                yield Path(str(value))
            except Exception:
                continue
        else:
            yield Path(line)


def verify_image(path: Path) -> Optional[str]:
    """Return Pillow's image format if verifiable, else None."""
    if Image is None:
        # Fallback: basic extension-based guard; not bulletproof
        return path.suffix.lstrip(".").upper() or None
    try:
        with Image.open(path) as img:
            img.verify()
            return (img.format or "").upper() or None
    except Exception:
        return None


def main() -> None:
    config = parse_args()

    for path in read_paths(config):
        if not path.exists() or not path.is_file():
            if config.output_format == "jsonl":
                sys.stdout.write(json.dumps({"path": str(path), "valid": False, "reason": "missing"}) + "\n")
            continue

        fmt = verify_image(path)
        is_valid = fmt is not None and (config.allow_formats is None or fmt in config.allow_formats)

        if config.output_format == "jsonl":
            sys.stdout.write(json.dumps({"path": str(path), "valid": bool(is_valid), "format": fmt}) + "\n")
        else:
            if is_valid:
                sys.stdout.write(str(path) + "\n")

    sys.stdout.flush()


if __name__ == "__main__":
    main()


