#!/usr/bin/env python3
"""Merge a multi-view turntable capture session."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from specscan.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["scan-session", *sys.argv[1:]]))

