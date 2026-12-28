# Mechanical design - SpecScan v0.1

**Status: design-stage packaging concept.** Dimensions, tolerances, fastener
stack-up and manufacturability require review before cutting metal or printing
the final parts.

Team context: Sun Haochen owns vision, software, electronics, firmware and
system integration; Yin Jiawei is the mechanical design lead. The CAD in this
v0.1 package is a design draft.

![Mechanical layout](drawings/rig_layout.png)

## Coordinate convention

- `x`: stereo baseline direction (left to right).
- `y`: vertical, positive up.
- `z`: camera-to-object direction.
- The camera bar centre is at `y = +80 mm`, `z = 0`; the camera boards are at
  `x = +/-25 mm` (50 mm baseline), about `z = 18-25 mm` in front of the bar.
  The optical axes are pitched 18 degrees downward.
- The turntable axis is at `x = 0`, `z = 250 mm`; the plate top is at
  `y = -40 mm`. The nominal sample centre is at `y = 0`, 40 mm above the plate.
- The camera bar is at `y = +80 mm`; the object centre is at `y = 0`. The
  nominal camera-bar-to-sample-centre distance along `z` is 250 mm (about
  225-232 mm from the lens plane, depending on the stack-up).
- The base is 220 x 460 x 8 mm, top at `y = -80 mm`.
- The marker board is on the turntable top; its board frame uses `z` as the
  marker-face normal, and the sample sits 40 mm in front of the marker plane.

## Key dimensions

| Item | Value |
|---|---:|
| Stereo baseline | 50 mm |
| Nominal working distance (camera bar to sample centre) | 250 mm |
| Camera pitch | 18 degrees down |
| Turntable plate | 160 mm diameter x 6 mm |
| Marker board | four 30 mm ArUco markers (DICT_4X4_50, IDs 0-3) |
| Marker centres | (+/-40, +/-40) mm on the board |
| Base | 220 x 460 x 8 mm |
| Post | 40 x 40 x 220 mm; top at y=+140 |
| Camera bar | 160 x 40 x 12 mm |
| Sample height above plate | 40 mm nominal |

At a 250 mm working distance and 50 mm baseline, the nominal disparity at the
sample centre is about 280 px for a 1400 px focal length, and the nominal
depth sensitivity is about 0.89 mm per pixel before subpixel interpolation.
These are design estimates; the real calibration governs.

## Parts

| Part | Envelope | Material / process | Purpose |
|---|---|---|---|
| `base_plate` | 220 x 460 x 8 mm | aluminium plate; hole pattern | Base, post mount, turntable bearing, motor mount |
| `post` | 40 x 40 x 220 mm | PETG prototype or 2040 extrusion | Camera bar support; vertical clamp slot |
| `arm` | 40 x 40 mm flange + 54 mm beam | PETG or aluminium | Clamp tongue in post slot; flange for camera bar |
| `camera_bar` | 160 x 40 x 12 mm | PETG prototype or aluminium | 50 mm stereo baseline; camera mounts |
| `camera_wedge` | 44 x 44 mm, 18 deg face | PETG | 18 degree camera mount wedge |
| `camera_plate` | 44 x 44 x 4 mm | PETG or FR4 | Camera board mount; 16 mm lens bore |
| `turntable_plate` | 160 mm diameter x 6 mm | aluminium or acrylic | Turntable; four marker pockets; central sample recess |
| `turntable_hub` | 40 mm diameter x 34 mm | PETG or aluminium | Shaft hub; set screw; plate mount |
| `motor_bracket` | 60 x 60 x 4 mm | aluminium | NEMA17 mount under the base |
| `sample_nest` | 40 mm diameter x 12 mm | PETG | Removable sample holder; putty insert |
| `reference_artifact` | 60 x 40 x 35 mm | PETG print | Dimensional test object; see measurement sheet |

![CAD assembly](drawings/rig_assembly.png)

The camera board sits between the 44 x 44 mm camera plate and the 18 degree
wedge; the CAD does not model the 5 mm board/standoff stack. The fastener
stack-up and cable routing must be reviewed before printing. The camera
envelope is assumed to be 36 x 36 mm; measure the actual camera board and lens
mount before finalising the plate.

## Marker board

The turntable plate carries four 30 mm ArUco markers (DICT_4X4_50, IDs 0-3) at
`(+/-40, +/-40) mm`. The printed markers are shown in
[`drawings/aruco_markers_A4.pdf`](drawings/aruco_markers_A4.pdf); print at
100% and verify a marker edge is 30.0 mm. The example layout uses a 5 mm quiet
zone around each marker; do not mirror the sheet.

The marker board is the scale and registration reference. Its board frame is
defined by the markers themselves; the sample sits on the negative-z side of
the marker face. The software uses `MarkerBoard` in
`software/specscan/config.py` for the same layout.

## Printable calibration targets

- [`drawings/aruco_markers_A4.pdf`](drawings/aruco_markers_A4.pdf): four 30 mm
  markers on A4. Print at 100%; verify one edge with calipers.
- [`drawings/checkerboard_A3.pdf`](drawings/checkerboard_A3.pdf): 9 x 6 squares
  of 30 mm on A3, 8 x 5 inner corners. Board size 330 x 240 mm including the
  white border.

The checkerboard is used by `software/scripts/calibrate_from_images.py` and
`calibrate_stereo_from_images.py`. Keep the board flat; a warped paper print
invalidates the calibration.

## Reference artifact

[`cad/parts/reference_artifact.stl`](cad/parts/reference_artifact.stl) is a
small 3D-printable test object with a 60 x 40 x 20 mm base, a 20 mm diameter
boss and a 30 x 20 x 10 mm step. It is intended to be printed, measured with a
CMM/caliper, then scanned. The measurement sheet is
[`reference_artifact_measurement_sheet.md`](reference_artifact_measurement_sheet.md).

![Reference artifact](drawings/reference_artifact.png)

Do not assume the CAD nominal dimensions are the printed dimensions. Print,
measure, and record the actual reference values first.

## Print / fabrication notes

- The base is longer than a 200 x 200 mm printer bed. Use an aluminium plate
  cut at the university workshop, or split the base and add a stiffening rail.
- The post and camera bar can be 3D printed in PETG or made from 2040/2020
  aluminium extrusion with printed brackets. Recheck stiffness after choosing
  the material.
- The camera wedge face is 18 degrees; the camera plate is designed for a
  36 x 36 mm board envelope and a 16 mm lens bore. Check the camera and lens
  barrel before printing.
- Use M3/M4 fasteners with washers and thread inserts in printed parts. Add a
  simple guard around the rotating turntable if other people use the scanner.
- Lighting is not modelled in the CAD. The BOM assumes two 12 V LED bars on
  magnetic or printed stands, or a ring light on a separate mini tripod.

## Limits of this package

- No tolerances, fits, fastener joint analysis, thermal analysis or FEA.
- Prototype build, assembled machine, baseline and turntable runout
  measurements are pending.
- No enclosure or operator guard.
- The turntable uses a single 608ZZ bearing and a direct-drive NEMA17; check
  axial play, radial runout and belt/backlash if a higher-repeatability stage is
  needed.
- The camera board stack-up and arm flange fastener layout are provisional
  and must be reviewed by the mechanical lead.

## Files

- `cad/build_scanner.py` - CadQuery parts and assembly; exports STEP/STL/SVG.
- `cad/render_drawings.py` - PNG export, cropping and the dimensioned layout.
- `cad/draw_targets.py` - printable ArUco and checkerboard sheets.
- `cad/parts/` - exported STEP/STL/SVG parts.
- `cad/rig_assembly.step` - assembly STEP.
- `drawings/` - layout, assembly and part drawings.
