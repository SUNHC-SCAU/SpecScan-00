# SpecScan

**Low-cost 3D digitization and dimensional measurement for small rigid laboratory samples and parts.**

> **Status: v0.1 design-stage bench prototype.**  
> This repository contains working software, synthetic and real-image
> validation, a CadQuery mechanical concept, electronics and firmware design,
> a bill of materials and a laboratory pilot plan.

[GitHub repository](https://github.com/SUNHC-SCAU/SpecScan-02) · [CAD](mechanical/) · [Electronics](electronics/) · [Firmware](firmware/) · [Software](software/) · [Docs](docs/)

![Mechanical layout](mechanical/drawings/rig_layout.png)

## What problem does it solve?

University laboratories and small workshops often need a quick 3D
measurement of a small rigid object: a seed or shell, a small machined or
3D-printed part, a bone or mineral specimen, a sample holder. A coordinate
measuring machine or industrial CT gives a trusted reference but is not always
available, and consumer 3D scanners rarely give a traceable, repeatable
measurement workflow. SpecScan v0.1 explores a low-cost desktop alternative:

- a 50 mm stereo pair with two USB cameras;
- a 160 mm motorised turntable with four 30 mm ArUco markers;
- an 18 degree downward camera angle so the turntable markers remain visible;
- checkerboard calibration, marker-based scale and registration, SGBM dense
  stereo, background-subtracted object segmentation, multi-view merging and
  dimensional reporting;
- a reference-artifact measurement sheet and a four-week laboratory pilot
  plan (see [docs/04_real_data_plan.md](docs/04_real_data_plan.md)).

The project is deliberately narrow: **20-50 mm rigid samples under controlled
lighting**, not general photogrammetry and not a replacement for a CMM.

## What is in the repository

| Area | What is here |
|---|---|
| Software | Camera/stereo calibration, ArUco board pose, SGBM stereo, background and marker masking, marker-frame merging, OBB/plane/sphere/convex-hull measurements, session processing and CLI |
| Real-data validation | Six TIP3D V2 images (CC BY 4.0) and a reproducible marker/scale consistency check |
| Mechanical | 11 CadQuery part families, assembly STEP/SVG, dimensioned layout, printable checkerboard and ArUco sheets, reference-artifact STL and measurement sheet |
| Electronics | ESP32-S3/TMC2209/NEMA17 architecture, pin map, power budget, lighting and e-stop notes |
| Firmware | ESP32-S3 Arduino/PlatformIO source with a JSON-line protocol; not compiled in this repository |
| BOM | About 2,136 RMB base estimate, plus an optional 600 RMB Raspberry Pi host |
| Documentation | Requirements, system design, validation, laboratory real-data plan, customer hypotheses, team/roadmap, references and provenance |

## Real-data validation at a glance

The TIP3D V2 sample `G-TS-O-HI-7` is included under `data/tip3d/`. It has two
calibrated cameras on **opposite sides** of a marker board (about 178 degrees
apart), so it validates marker pose, scale and repeatability, **not** a
parallel stereo dense-reconstruction path. The 25 mm marker size is the scale
reference.

| Check | Result |
|---|---:|
| Distributions / markers | 3 placements, 4 markers each |
| Marker-derived camera baseline | 459.49 mm (std 0.07 mm) |
| Marker-derived relative rotation | 178.42 deg (std 0.04 deg) |
| Max per-marker rotation deviation | 0.99 deg |
| Marker edges | mean 25.024 mm; 24.486-25.435 mm; max error 0.514 mm |
| Marker-centre distance repeatability | max std 0.049 mm across placements |

The marker-edge and marker-centre values are consistency checks on real
images. See
[`results/validation.html`](results/validation.html) and
[`docs/03_validation.md`](docs/03_validation.md).

Additional checks:

- 30 synthetic checkerboard views: RMS 0.0986 px; fx/fy error 0.175%/0.111%.
- 20 synthetic stereo views: rotation error 0.006 deg; translation error
  0.144 mm; baseline error 0.142 mm.
- A synthetic 3-view turntable session with background masks: 3/3 views used;
  a 30 mm textured square merged with an OBB of about 32.5 x 32.3 x 4.8 mm
  (edge/depth noise included).
- 20 CPU tests pass, including calibration, stereo, merge, measurement,
  protocol and real-data checks.

## How the scan works

1. **Calibrate**: print the A3 checkerboard, capture 20-30 views per camera,
   then capture paired views and run stereo calibration.
2. **Background pass**: with the turntable empty, capture the same 36 angles
   (10 degree steps) to build per-view foreground masks.
3. **Sample pass**: place the sample in the central nest, capture 36 stereo
   pairs with fixed exposure, gain and white balance.
4. **Per view**: rectify, compute SGBM disparity, remove marker pixels,
   subtract the background mask, resolve the board pose from the markers and
   transform the object cloud into the marker-board frame.
5. **Merge and measure**: voxel-downsample, remove statistical outliers, and
   report the oriented bounding box / convex hull and selected dimensions.

The default design uses a 50 mm baseline at a 250 mm working distance with a
1400 px focal length. The nominal disparity at the sample centre is about
280 px, and the nominal depth sensitivity is about 0.89 mm per pixel before
subpixel interpolation. These are design estimates; the real calibration
governs.

## Quick start

```bash
python -m pip install -r requirements.txt
pytest -q
PYTHONPATH=software python -m specscan validate

# Camera and stereo calibration from checkerboard image folders
python software/scripts/calibrate_from_images.py \
  --images data/calibration/left --pattern 9 6 --square-mm 30 \
  --out results/left_calibration.json
python software/scripts/calibrate_stereo_from_images.py \
  --left-images data/calibration/stereo_left \
  --right-images data/calibration/stereo_right \
  --left-calib results/left_calibration.json \
  --right-calib results/right_calibration.json \
  --out results/rig.json

# Process a 36-view session
python software/scripts/scan_session.py \
  --session data/session --rig results/rig.json --out-dir results/session
```

Hardware capture is in `software/scripts/capture_session.py`; it requires two
UVC cameras, the ESP32 turntable and `pyserial`. Run it once with `--background`
and the turntable empty, then again with the sample in place.

## Validation and build status

**Covered by tests and validation**

- CPU tests for geometry, synthetic intrinsic/stereo calibration, marker board
  pose, relative camera pose, SGBM plane depth, multi-view merge, OBB
  measurement and the turntable protocol.
- Real-image marker/scale consistency on the included TIP3D sample.
- A synthetic 3-view turntable session with background masks.
- CAD rebuild and SVG/PNG drawing export.

**Pending**

- Physical rig, measured baseline, turntable runout and backlash, real camera
  calibration and a real 36-view sample scan.
- Firmware compile/flash and bench verification of the pin map and mechanisms.
- CMM/caliper reference measurement of the printed reference artifact.
- Laboratory user samples, interviews and feedback.
- Thermal drift, vibration, long-term repeatability, uncertainty budget, guard
  and enclosure.
- Certification and production design.

## Team

- **Sun Haochen (孙浩宸)** - vision, software, electronics, firmware, system
  integration and validation.
- **Yin Jiawei (尹嘉玮)** - mechanical design lead. The v0.1 CAD is a
  design-stage draft.

## License and data attribution

Repository code and original documentation: **All rights reserved**, copyright
2026 Sun Haochen and Yin Jiawei. The TIP3D subset under `data/tip3d/` remains
**CC BY 4.0** and is attributed in
[`data/tip3d/NOTICE.md`](data/tip3d/NOTICE.md). YCB is referenced, not bundled,
and remains under its own data/code licences. Dependencies retain their own
licences.
