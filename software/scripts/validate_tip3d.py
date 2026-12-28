#!/usr/bin/env python3
"""Validate the marker/scale chain on the included TIP3D sample."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from specscan.tip3d import validate_sample
from specscan.validation import write_validation_outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/tip3d/G-TS-O-HI-7")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()
    real = validate_sample(args.data_dir)
    write_validation_outputs(args.out_dir, args.data_dir, synthetic=None, real=real)
    print(f"wrote {Path(args.out_dir) / 'validation.json'}")
    print(f"wrote {Path(args.out_dir) / 'validation.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

