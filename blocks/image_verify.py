#!/usr/bin/env python3
"""
image_verify: Verify properties of images in a single block.

Current checks:
- File size (bytes)
- Pixel dimensions (width/height) if Pillow is available

Input (stdin):
- Default: newline-separated file paths
- JSONL: set --input-format jsonl, expects objects with a `path` field

Output (stdout):
- Default: newline-separated valid paths
- JSONL: set --format jsonl for objects with details

Examples:
  # Verify minimum bytes and dimensions, chaining from a lister
  python blocks/image_list.py --dir ./images \
    | python blocks/image_verify.py --min-bytes 20480 --min-width 256 --min-height 256

  # JSONL chaining with rich output
  python blocks/image_list.py --dir ./images --format jsonl \
    | python blocks/image_verify.py --input-format jsonl --format jsonl --min-width 512
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Optional, Tuple

try:
    from PIL import Image  # type: ignore
except Exception:
    Image = None  # type: ignore


@dataclass
class Config:
    min_bytes: Optional[int]
    min_width: Optional[int]
    min_height: Optional[int]
    input_format: str  # lines|jsonl
    output_format: str  # lines|jsonl


def parse_args(argv: Optional[List[str]] = None) -> Config:
    parser = argparse.ArgumentParser(
        description="Verify image size (bytes) and dimensions (pixels)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--min-bytes", type=int, default=None, help="Minimum file size in bytes")
    parser.add_argument("--min-width", type=int, default=None, help="Minimum pixel width")
    parser.add_argument("--min-height", type=int, default=None, help="Minimum pixel height")
    parser.add_argument("--input-format", choices=["lines", "jsonl"], default="lines")
    parser.add_argument("--format", dest="output_format", choices=["lines", "jsonl"], default="lines")

    args = parser.parse_args(argv)
    return Config(
        min_bytes=args.min_bytes,
        min_width=args.min_width,
        min_height=args.min_height,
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


def get_dimensions(path: Path) -> Optional[Tuple[int, int]]:
    if Image is None:
        return None
    try:
        with Image.open(path) as img:
            return img.size  # (width, height)
    except Exception:
        return None


def main() -> None:
    config = parse_args()
    for path in read_paths(config):
        if not path.exists() or not path.is_file():
            if config.output_format == "jsonl":
                sys.stdout.write(json.dumps({"path": str(path), "valid": False, "reason": "missing"}) + "\n")
            continue

        is_ok = True
        reason = None

        # File size check
        try:
            size_bytes = path.stat().st_size
        except Exception:
            size_bytes = None
        if config.min_bytes is not None and (size_bytes is None or size_bytes < config.min_bytes):
            is_ok = False
            reason = "too_small_bytes"

        # Dimension checks (only if thresholds provided)
        dims = get_dimensions(path)
        if is_ok and (config.min_width is not None or config.min_height is not None):
            if dims is None:
                is_ok = False
                reason = "no_dimensions"
            else:
                width, height = dims
                if config.min_width is not None and width < config.min_width:
                    is_ok = False
                    reason = "too_narrow"
                if is_ok and config.min_height is not None and height < config.min_height:
                    is_ok = False
                    reason = "too_short"

        if config.output_format == "jsonl":
            payload = {"path": str(path), "valid": bool(is_ok)}
            if size_bytes is not None:
                payload["size_bytes"] = size_bytes
            if dims is not None:
                payload["width"], payload["height"] = dims
            if reason is not None:
                payload["reason"] = reason
            sys.stdout.write(json.dumps(payload) + "\n")
        else:
            if is_ok:
                sys.stdout.write(str(path) + "\n")

    try:
        sys.stdout.flush()
    except Exception:
        pass


if __name__ == "__main__":
    main()



