# 01 - Problem, users and v0.1 requirements

## Problem

Laboratories and small workshops need quick, repeatable 3D dimensional checks
of small rigid objects: seed and shell samples, small machined or 3D-printed
parts, bone or mineral specimens, sample holders. A CMM or industrial CT gives
a trusted reference but is not always accessible for a quick student project.
Consumer scanners often produce a mesh without a calibrated scale, a reference
measurement or a clear failure record.

SpecScan v0.1 is a design-stage attempt at a low-cost, self-contained desktop
workflow for **20-50 mm rigid samples**:

- stereo capture with two USB cameras;
- a marker board on a motorised turntable;
- checkerboard calibration and marker-based scale;
- background-subtracted object segmentation;
- multi-view merge and dimensional report;
- an explicit reference-measurement and laboratory-user plan.

## Users and buyers (hypotheses)

Primary users:

- university laboratory technicians and graduate students;
- plant, animal, food, materials and engineering labs with small specimens or
  parts;
- student project teams and teaching labs;
- small workshops that need quick dimensional checks.

Potential buyers:

- a laboratory or teaching centre that already has a reference CMM/CT but
  wants a faster first-pass check;
- a small workshop that currently uses calipers and would pay for a
  repeatable digital record;
- a university lab that needs a low-cost digitisation workflow for teaching
  or outreach.

The candidate laboratories and public contact paths are in
[`04_real_data_plan.md`](04_real_data_plan.md).

## User jobs

1. Measure an object's overall dimensions and a few selected features.
2. Keep a 3D model and an image record for later comparison.
3. Check a 3D-printed or machined part against a reference value or drawing.
4. Digitise a specimen for teaching or display.
5. Produce a short report that a lab user can review and accept or reject.

## v0.1 functional requirements

- **R1 - Calibration**: calibrate each camera from checkerboard images and
  estimate the stereo transform from paired images.
- **R2 - Stereo capture**: accept two calibrated images and produce a dense
  point cloud.
- **R3 - Marker scale**: detect four 30 mm ArUco markers on the turntable and
  estimate the board pose and scale.
- **R4 - Background**: support an empty-turntable capture at the same angles
  to isolate the sample.
- **R5 - Merge**: merge multiple views in the marker-board frame.
- **R6 - Measurement**: report an OBB, convex-hull volume/area, selected
  distances and a flat-object measurement fallback.
- **R7 - Report**: write JSON and HTML validation reports.
- **R8 - Control**: provide a JSON-line turntable protocol and a host
  simulator.
- **R9 - Hardware definition**: CAD, electronics, firmware source and BOM.

## Non-functional requirements

- CPU-only software; no GPU requirement.
- Deterministic synthetic tests.
- Low-cost modules; base BOM about 2,136 RMB excluding the host.
- Reproducible commands and stored validation results.

## Design targets

- Sample size: roughly 20-50 mm; clear sample area about 50 mm across.
- Turntable: 160 mm plate, 36 stereo views at 10 degrees.
- Nominal 50 mm baseline, 250 mm working distance, 1400 px focal length.
- Design depth sensitivity: about 0.89 mm per pixel before subpixel
  interpolation.
- A dimensional error target of roughly 1 mm or better for simple rigid
  samples under controlled conditions, to be established with the reference
  artifact and CMM/caliper.

## Non-goals for v0.1

- no certified metrology or uncertainty budget;
- no flight, space, aerospace or safety certification;
- no industrial production line;
- no transparent, highly reflective, flexible, wet or live samples as the
  first target;
- no custom PCB, moulded enclosure or operator guard;
- no customer pilot or payment.

## Success criteria for the first four-week pilot

- print and measure the reference artifact with a CMM/caliper;
- get 10-20 real samples from two laboratories;
- scan each sample at least three times with fixed settings;
- obtain an independent reference value for each sample;
- have at least one laboratory user review a report and state what is wrong
  or missing;
- preserve raw images, calibration, reference values and failure cases.

The first validation uses the self-printed artifact; the laboratory pilot
follows.
