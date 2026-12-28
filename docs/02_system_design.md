# 02 - System design

## Overview

SpecScan v0.1 is a stop-and-capture stereo scanner on a motorised turntable.
The host controls a single-axis turntable, captures stereo pairs at 36 angles,
estimates the board pose from four 30 mm ArUco markers, transforms each view
into the marker-board frame and merges the object cloud.

![Mechanical layout](../mechanical/drawings/rig_layout.png)

## Coordinate frames

- **Mechanical frame**: x baseline, y up, z camera-to-object. The camera bar is
  at y=+80 mm; the turntable axis is at z=250 mm; the plate top is at y=-40 mm.
  The camera boards sit about 18-25 mm in front of the camera bar, so the
  lens-to-sample distance is about 225-232 mm; the 250 mm figure is the nominal
  camera-bar-to-sample-centre working distance. Calibration sets the real
  geometry.
- **Board frame**: attached to the turntable markers. Local z is the
  marker-face normal; the sample sits 40 mm in front of the marker plane. The
  four marker centres are at (+/-40, +/-40, 0) mm.
- **Camera frame**: OpenCV convention, +z forward. The nominal synthetic rig
  is a parallel pair with a 50 mm baseline; the real rig's 18 degree downward
  pitch is absorbed by stereo calibration.

The mechanical camera angle is 18 degrees downward so the turntable markers
are visible. The synthetic calibration benchmark uses a nominal parallel pair;
the physical rig uses the 18 degree downward geometry.

## Optical and mechanical parameters

| Parameter | Nominal value |
|---|---:|
| Stereo baseline | 50 mm |
| Working distance (camera bar to sample centre) | 250 mm |
| Image size | 1280 x 800 |
| Focal length | 1400 px (design value) |
| Camera pitch | 18 degrees down |
| Turntable plate | 160 mm diameter |
| Marker size / count | 30 mm / four |
| Marker centres | +/-40 mm in x and y on the board |
| Sample centre height above plate | 40 mm |
| Estimated horizontal / vertical FOV at 250 mm | about 223 x 143 mm |

For a stereo pair, disparity is approximately `d = f * B / Z`. At the design
values, the sample-centre disparity is about 280 px and the depth sensitivity
is about `Z^2 / (f B) = 0.89 mm/px` before subpixel interpolation. The real
calibration and lens distortion determine the actual values.

## Calibration

1. Print the A3 checkerboard (9 x 6 squares, 30 mm, 8 x 5 inner corners).
2. Capture 20-30 views per camera at different tilts and positions.
3. Run `calibrate_from_images.py` for each camera.
4. Capture paired stereo checkerboard views and run
   `calibrate_stereo_from_images.py`.
5. Save the stereo rig JSON and check reprojection RMS.

The synthetic benchmark uses 30 views for intrinsics and 20 paired views for
stereo. Real camera calibration must be done on the physical rig.

## Capture

The turntable controller accepts JSON lines over USB serial. The host:

1. homes the turntable;
2. moves to 0, 10, ..., 350 degrees;
3. waits for idle and a short settle time;
4. captures a left/right pair with fixed exposure, gain and white balance.

An empty-turntable background pass is recommended at the same angles. The
foreground mask is the absolute difference between the sample image and the
background image. Without a background pass, the pipeline falls back to the
board plane and a 25 mm sample radius.

## Marker board and segmentation

The board carries four 30 mm ArUco markers (DICT_4X4_50, IDs 0-3). The software:

- detects markers in the left image;
- masks the marker regions before using the stereo cloud;
- solves the board pose with PnP;
- transforms the cloud into the board frame;
- keeps points in front of the board and within the sample radius.

Marker masking prevents the high-contrast marker pattern from producing false
disparities. In a real capture, background subtraction removes most SGBM edge
halo; without backgrounds, a few millimetres of halo can remain.

## Stereo and multi-view merge

- Rectify the pair with the calibrated intrinsics and extrinsics.
- Compute an SGBM disparity map and reproject to a 3D cloud.
- Remove marker pixels; optionally subtract the empty-board mask.
- Estimate the board pose and express the cloud in the board frame.
- Voxel-downsample, remove statistical outliers and merge all views.

The turntable angle does not need to be known exactly for merging; the marker
board provides the registration. The angle is used for capture timing and
repeatability, not as a precision encoder.

## Measurement

The current measurement module reports:

- oriented bounding box (PCA; for a flat plate or square, a 2D minimum-area
  rectangle fallback avoids the degenerate PCA orientation);
- convex-hull volume and area (a convex approximation, not a true volume for
  concave objects);
- plane and sphere fits for diagnostics;
- pairwise distances.

The reference artifact has distinct dimensions (60 x 40 x 20 mm base) and is
intended to be printed and measured before scanning. Do not compare the
scanner against CAD nominal values; compare it against the measured reference.

## Electronics and firmware

- Host / USB hub / two USB cameras.
- ESP32-S3 controls a TMC2209 and NEMA17 through STEP/DIR/EN.
- Home microswitch at 0 degrees; e-stop NC contact in the 12 V motor rail and
  an auxiliary input to GPIO8.
- Two 12 V LED bars dimmed by a logic-level MOSFET.
- A 12 V 5 A PSU and an optional 5 V buck.

See [`../electronics/README.md`](../electronics/README.md) and
[`../firmware/README.md`](../firmware/README.md). The firmware source is not
compiled or hardware-tested in this repository.

## Safety and limitations

- The turntable can pinch; keep hands and cables clear and add a guard if
  others use the scanner.
- The e-stop is a hardware motor-rail cutoff; the firmware input is
  supplementary, not safety-rated.
- The camera and object illumination must be fixed during a scan.
- Large samples can occlude the markers; the v0.1 clear area is about 50 mm.
- Transparent, mirror-like, wet or deformable samples are not supported in
  v0.1.
- No enclosure, thermal control, vibration isolation, formal uncertainty
  budget or certified reference is included.
