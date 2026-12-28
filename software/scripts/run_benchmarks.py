#!/usr/bin/env python3
"""Run the synthetic calibration and stereo benchmarks."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from specscan.validation import run_synthetic_benchmarks, write_validation_outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="results")
    parser.add_argument("--calibration-views", type=int, default=30)
    parser.add_argument("--stereo-views", type=int, default=20)
    args = parser.parse_args()
    synthetic = run_synthetic_benchmarks(args.calibration_views, args.stereo_views)
    write_validation_outputs(args.out_dir, "data/tip3d/G-TS-O-HI-7", synthetic=synthetic, real=None)
    print(f"wrote {Path(args.out_dir) / 'validation.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

