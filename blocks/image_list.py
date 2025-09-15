#!/usr/bin/env python3
"""
List image files under a directory (recursively) for downstream blocks.

Reads nothing from stdin. Emits either newline-separated paths (default)
or JSON Lines with basic metadata using --format jsonl.

Example:
  python blocks/image_list.py --dir /path/to/images --extensions jpg,png | \
    python blocks/image_verify_type.py --allow jpeg,png
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional


SUPPORTED_DEFAULT_EXTS = {"jpg", "jpeg", "png", "webp", "gif", "bmp", "tiff"}


@dataclass
class Config:
    root_dir: Path
    recursive: bool
    extensions: Optional[set[str]]
    emit_format: str  # lines|jsonl


def parse_args(argv: Optional[List[str]] = None) -> Config:
    parser = argparse.ArgumentParser(
        description="List image files under a directory for chaining",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--dir",
        dest="root_dir",
        required=True,
        help="Directory to scan recursively for images.",
    )
    parser.add_argument(
        "--no-recursive",
        dest="recursive",
        action="store_false",
        help="Do not scan subdirectories.",
    )
    parser.add_argument(
        "--extensions",
        default=",".join(sorted(SUPPORTED_DEFAULT_EXTS)),
        help="Comma-separated list of allowed file extensions (case-insensitive).",
    )
    parser.add_argument(
        "--format",
        choices=["lines", "jsonl"],
        default="lines",
        help="Output format: newline-separated paths or JSON Lines.",
    )

    args = parser.parse_args(argv)
    exts = {e.strip().lower().lstrip(".") for e in args.extensions.split(",") if e.strip()}

    return Config(
        root_dir=Path(args.root_dir),
        recursive=bool(args.recursive),
        extensions=exts if exts else None,
        emit_format=args.format,
    )


def iter_files(config: Config) -> Iterable[Path]:
    root = config.root_dir
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Directory not found or not a dir: {root}")

    if config.recursive:
        walker = root.rglob("*")
    else:
        walker = root.glob("*")

    for path in walker:
        if not path.is_file():
            continue
        if config.extensions is not None:
            ext = path.suffix.lower().lstrip(".")
            if ext not in config.extensions:
                continue
        yield path


def emit(config: Config, paths: Iterable[Path]) -> int:
    count = 0
    if config.emit_format == "lines":
        for p in paths:
            sys.stdout.write(str(p) + "\n")
            count += 1
        return 0 if count > 0 else 0

    # jsonl
    for p in paths:
        try:
            stat = p.stat()
            payload = {
                "path": str(p),
                "size_bytes": stat.st_size,
                "mtime": int(stat.st_mtime),
                "ext": p.suffix.lstrip("."),
            }
        except Exception as exc:
            payload = {"path": str(p), "error": str(exc)}
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        count += 1
    return 0


def main() -> None:
    config = parse_args()
    try:
        paths = iter_files(config)
        rc = emit(config, paths)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
    sys.exit(rc)


if __name__ == "__main__":
    main()


