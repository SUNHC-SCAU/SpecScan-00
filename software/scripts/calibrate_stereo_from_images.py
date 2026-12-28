#!/usr/bin/env python3
"""Calibrate stereo extrinsics from paired checkerboard image directories."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from specscan.cli import main


if __name__ == "__main__":
    raise SystemExit(main(["stereo-calibrate", *sys.argv[1:]]))

