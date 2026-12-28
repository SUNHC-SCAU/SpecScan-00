# Software

CPU-only Python/OpenCV toolchain for the SpecScan v0.1 concept. It covers
checkerboard calibration, ArUco marker-board pose, SGBM stereo, background and
marker masking, marker-frame merging, dimensional measurements, report
generation and a turntable session runner.

## Install and test

```bash
python -m pip install -r requirements.txt
pytest -q
```

The tests run without a GPU, camera or network. The TIP3D real-data test uses
the six images in `data/tip3d/`.

## Modules

| Module | Function |
|---|---|
| `config.py` | Camera, stereo-rig and marker-board configuration; default 50 mm baseline, 250 mm working distance, 1280 x 800 images |
| `geometry.py` | Poses, projection, triangulation, rigid/similarity transforms, summaries |
| `calibration.py` | Checkerboard rendering/detection, intrinsics, stereo calibration, synthetic benchmarks |
| `markers.py` | ArUco detection, marker/board PnP, relative pose, triangulation, marker masks |
| `render.py` | Synthetic marker boards, textured planes, overlays and test images |
| `stereo.py` | Rectification, SGBM disparity, point clouds, voxel downsample and depth crops |
| `multiview.py` | Board-frame extraction, outlier filtering, merge and ICP |
| `measure.py` | OBB (with a flat-object 2D minimum-area fallback), plane/sphere fits and convex hull |
| `session.py` | Multi-view capture-session processing with optional background masks |
| `tip3d.py` | Real-image TIP3D marker/scale validation |
| `validation.py` | Synthetic and real validation report assembly |
| `control.py` | Host-side JSON turntable protocol and simulator |
| `cli.py` | `calibrate`, `stereo-calibrate`, `scan`, `scan-session`, `validate` |

## CLI

Run commands from the repository root with `PYTHONPATH=software`:

```bash
python -m specscan validate
python -m specscan scan --left L.png --right R.png --rig results/rig.json --out-dir results/scan
python -m specscan scan-session --session data/session --rig results/rig.json --out-dir results/session
```

`scan` processes one stereo pair. `scan-session` expects one folder per view
with `left.png` and `right.png`, and optionally `background_left.png` and
`background_right.png`. It writes `object_cloud.ply` and
`session_summary.json`.

## Capture workflow

1. Calibrate each camera with 20-30 checkerboard views; calibrate the stereo
   pair from paired views.
2. With the turntable empty, run `capture_session.py --background` for 36
   angles at 10 degree steps.
3. Place the sample in the centre nest and run the same script without
   `--background`.
4. Run `scan-session`.

The camera capture script uses OpenCV `VideoCapture` and the ESP32 serial
protocol. Some UVC cameras ignore OpenCV exposure/white-balance controls; use
the vendor tool or `v4l2-ctl` and keep the settings fixed.

## Segmentation

The marker board is the registration and scale target. Each left image is
checked for the four markers; marker pixels are masked from the stereo cloud so
their high-contrast pattern does not create false disparities.

If empty-turntable background images are available, the difference mask
isolates the sample and removes SGBM edge halo. Without backgrounds, the
fallback keeps points in front of the board within a 25 mm radius. The fallback
is less accurate at depth discontinuities and can include a few millimetres of
edge halo.

The chosen 25 mm radius reflects the v0.1 clear sample area (about 50 mm
diameter). Larger samples can occlude the markers and need a larger board
and/or a longer working distance.

## Validation output

- `results/validation.json` - machine-readable synthetic and real checks.
- `results/validation.html` - tables and the TIP3D annotation/repeatability
  figures.
- `results/synthetic_session/` - a synthetic 3-view session result.
- `results/synthetic_session.png` - board-frame plot of the merged synthetic
  square.

Current results: 20 tests pass; synthetic intrinsic calibration RMS 0.0986 px;
synthetic stereo translation error 0.144 mm; synthetic plane median depth
250.0 mm with mean absolute error 0.124 mm; TIP3D marker-centre repeatability
std <= 0.049 mm.
