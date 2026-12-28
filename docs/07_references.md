# 07 - References and data sources

## Data

- **TIP3D**: Polikarpov, Kakade and Müller, *TIP3D: An In-the-Wild Benchmark
  Dataset For 3D-Reconstruction Of Tiny Industrial Parts* (V2), Zenodo,
  DOI [10.5281/zenodo.22771386](https://doi.org/10.5281/zenodo.22771386).
  Licence CC BY 4.0. Six images from sample `G-TS-O-HI-7` are included with
  attribution in `data/tip3d/NOTICE.md`.
- **YCB Object and Model Set**: Calli et al., *Benchmarking in Manipulation
  Research: The YCB Object and Model Set and Benchmarking Protocols*, IEEE
  Robotics & Automation Magazine, 2015. Data site:
  <https://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/>; object-set
  page: <http://www.ycbbenchmarks.com/object-set/>. No YCB files are bundled.

## Software and libraries

- OpenCV (camera calibration, ArUco, SGBM, rectification).
- NumPy and SciPy (geometry, KD-tree, convex hull, statistics).
- Matplotlib (figures and validation plots).
- Pillow (drawing crop/export).
- CadQuery (parametric CAD and STEP/STL/SVG export).
- ArduinoJson and AccelStepper (ESP32 firmware dependencies; not compiled in
  this repository).

## SCAU references in the real-data plan

The laboratory and equipment leads in
[`04_real_data_plan.md`](04_real_data_plan.md) are based on public SCAU pages
and public notices. They are leads for contact.

## Scope

References are cited for provenance and method context. The TIP3D subset
retains its CC BY 4.0 attribution; YCB is referenced but not redistributed.
