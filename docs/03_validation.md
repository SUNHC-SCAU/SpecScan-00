# 03 - Validation

## Status

This is a design-stage validation package. It contains synthetic benchmarks,
real-image marker/scale consistency checks on TIP3D, and an end-to-end
synthetic turntable-session test.

The full tables and figures are in
[`../results/validation.html`](../results/validation.html); the machine-readable
results are in [`../results/validation.json`](../results/validation.json).

## Synthetic intrinsic calibration

30 checkerboard views, 9 x 6 squares of 30 mm, synthetic 1280 x 800 camera with
unknown pose variation.

| Metric | Result |
|---|---:|
| Views used | 30 |
| RMS reprojection | 0.0986 px |
| fx relative error | 0.175% |
| fy relative error | 0.111% |
| cx error | -2.03 px |
| cy error | -0.03 px |

This checks that the calibration code recovers a known pinhole camera from
synthetic images.

## Synthetic stereo calibration

20 paired checkerboard views with a nominal 50 mm parallel baseline.

| Metric | Result |
|---|---:|
| Views used | 20 |
| RMS reprojection | 0.0931 px |
| Rotation error | 0.0063 deg |
| Translation error | 0.144 mm |
| Baseline error | 0.142 mm |

The synthetic pair is noise-free and exactly parallel; the result is a code
check.

## Synthetic SGBM plane depth

An 80 mm textured plane at a known 250 mm depth is rendered as a stereo pair
and reconstructed.

| Metric | Result |
|---|---:|
| Central points | 94,105 |
| Median z | 250.000 mm |
| Mean absolute z error | 0.124 mm |
| Expected z | 250.0 mm |

This is a dense-stereo sanity check on a synthetic plane. Real objects with
curvature, occlusion, specularity and textureless regions will be harder.

## TIP3D real-image marker and scale consistency

The included TIP3D sample `G-TS-O-HI-7` has two calibrated cameras on opposite
sides of a marker board (about 178 degrees apart). The 25 mm marker size is the
scale reference. This is **not** a parallel stereo pair, so it is not used as
a dense-stereo benchmark.

| Check | Result |
|---|---:|
| Placements / markers | 3 / 4 each |
| Marker-derived baseline | 459.49 mm (std 0.07 mm) |
| Marker-derived relative rotation | 178.42 deg (std 0.04 deg) |
| Max per-marker rotation deviation | 0.99 deg |
| Max per-marker translation deviation | 6.73 mm |
| Marker edges measured | 48 |
| Marker edge mean | 25.024 mm |
| Marker edge range | 24.486-25.435 mm |
| Max marker-edge error from 25 mm | 0.514 mm |
| Max marker-centre distance std | 0.049 mm |

Interpretation:

- The four markers in each placement give a consistent camera relative pose;
  the spread is under 1 degree.
- The 25 mm marker size provides the scale. Triangulated marker edges are
  close to 25 mm, and the same board geometry is consistent across three
  placements to about 0.05 mm.
- The 25 mm marker size is an input; the triangulated marker edges and board
  geometry are consistency checks. Absolute accuracy requires a separately
  measured marker and a CMM or known artifact.
- The 6.73 mm max translation deviation is dominated by the most oblique
  marker; it is reported.

The raw images and attribution are in `data/tip3d/`; the validation code is
`software/specscan/tip3d.py`.

## Synthetic three-view turntable session

The test suite builds a small stereo session with three turntable angles, an
empty-board background image per view, four markers and a 30 mm textured
square 40 mm in front of the board. It runs the full path: stereo, marker
pose, foreground mask, board-frame extraction, merge and OBB measurement.

| Metric | Result |
|---|---:|
| Views used | 3 / 3 |
| Board reprojection errors | 0.16-0.53 px |
| Merged object points (1 mm voxel) | 1,301 |
| OBB, sorted | about 4.8 x 32.3 x 32.5 mm |
| Two largest OBB extents | 32.3 and 32.5 mm (expected 30 mm square) |

The OBB's two large dimensions are close to the 30 mm synthetic square; the
small dimension is SGBM depth noise/edge thickness. The background mask is
essential: without it, the SGBM edge halo can inflate a flat 30 mm square to
about 42 mm. The flat-object OBB fallback was added after observing the PCA
orientation degeneracy on this square.

This is a synthetic pipeline test, not a real sample measurement.

## Test suite

`pytest -q` runs 20 CPU tests, including:

- geometry and transform round trips;
- synthetic intrinsics and stereo calibration;
- marker board pose and relative camera pose;
- SGBM known-depth plane;
- board-frame merge, ICP and outlier filtering;
- OBB, plane, sphere and convex-hull measurements;
- turntable protocol and limits;
- real TIP3D marker/scale consistency;
- the full synthetic three-view session.

## Pending validation

- Physical stereo calibration, baseline measurement and lens distortion.
- A real object scan, CMM/caliper reference and uncertainty budget.
- A real laboratory user, museum sample or customer.
- Firmware compile/run, motor current, home repeatability and e-stop test.
- Thermal drift, vibration, lighting repeatability and long-term stability.
- An enclosure, guard and production design.

## Next validation steps

1. Print `mechanical/cad/parts/reference_artifact.stl`; measure it with a CMM or
   calibrated caliper; record the values in
   `mechanical/reference_artifact_measurement_sheet.md`.
2. Build the rig; measure the baseline, camera height, turntable runout and
   marker positions.
3. Calibrate the real cameras and capture a 36-view session with and without
   the sample (background pass).
4. Repeat the scan at least three times; report mean, standard deviation and
   maximum error separately from the reference instrument.
5. Contact the SCAU laboratories listed in
   [`04_real_data_plan.md`](04_real_data_plan.md), with written data-use
   permission and real sample feedback.
