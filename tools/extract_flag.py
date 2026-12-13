#!/usr/bin/env python3
"""Extract WTCTT2026 flags from a file or stdin."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


DEFAULT_PATTERN = rb"WTCTT2026\{[^}\r\n]{1,256}\}"


def extract(data: bytes, pattern: bytes = DEFAULT_PATTERN) -> list[bytes]:
    return list(dict.fromkeys(re.findall(pattern, data)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="read from file instead of stdin")
    parser.add_argument("--pattern", help="override regex pattern")
    args = parser.parse_args()

    data = args.file.read_bytes() if args.file else sys.stdin.buffer.read()
    pattern = args.pattern.encode() if args.pattern else DEFAULT_PATTERN
    flags = extract(data, pattern)
    for flag in flags:
        print(flag.decode(errors="replace"))
    return 0 if flags else 1


if __name__ == "__main__":
    raise SystemExit(main())
