# 06 - Team, status and roadmap

## Team and contributions

- **Sun Haochen (孙浩宸)** - vision, software, electronics, firmware, system
  integration, validation and documentation. Responsible for the repository
  and the technical work.
- **Yin Jiawei (尹嘉玮)** - mechanical design lead. The v0.1 CAD package is a
  design-stage draft.

## Current status (v0.1)

- Software: calibration, markers, stereo, background/marker masks, merging,
  measurement, session processing, CLI and 20 CPU tests.
- Validation: synthetic calibration/stereo/plane, real TIP3D marker/scale
  consistency, synthetic three-view session.
- Mechanical: 11 CadQuery part families, assembly, layout, printable targets
  and reference-artifact STL.
- Electronics/firmware: architecture, pin map, power budget, BOM and firmware
  source; hardware bring-up pending.
- Users: laboratory interviews and sample scans are planned.

## Next four weeks

| Week | Work | Evidence |
|---|---|---|
| 1 | Print reference artifact at 工训中心; measure with CMM or caliper; build a simple fixture and print the camera mounts | reference measurement sheet; assembly photos |
| 2 | Buy/borrow cameras, PSU, motor, driver, ESP32 and bearings; build the base/turntable; verify home switch and e-stop | bench current log; home repeatability; no-load motion |
| 3 | Calibrate each camera and the stereo pair; capture an empty-board background pass and a 36-view sample pass; check marker visibility | calibration JSON; raw images; reprojection RMS |
| 4 | Contact two SCAU labs; get 10-20 samples and a reference value; run three repeats; have a user review the report | signed data-use note; sample ledger; user feedback |

## Next eight weeks

- Fix the failure modes found in the first real capture: marker occlusion,
  background changes, lighting, turntable repeatability and cable motion.
- Build a v0.2 enclosure/guard, improve the camera mount stack-up and add a
  proper bearing arrangement if runout/backlash is too high.
- Test the reference artifact and 10-20 lab samples against CMM/caliper values.
- Decide whether to continue with a laboratory-focused tool, a teaching
  scanner, or a different niche.

## Six-to-twelve-month direction

- If the user feedback supports the problem, build a small pilot with one
  laboratory and document a reference-data set.
- Keep the metrology path: calibration, uncertainty, repeatability, reference
  artifacts.
- Keep the space/aerospace interest as a long-term application area
  (AIT/metrology/test).

## Risks and mitigation

| Risk | Mitigation |
|---|---|
| Mechanical parts not built | Start with printed prototypes; use 工训中心 for CMM, cutting and 3D printing; Yin records mechanical work and fabrication evidence |
| Marker occlusion / small clear area | Start with 20-50 mm samples; use a larger board/working distance for larger samples |
| Stereo halo / textureless surfaces | Capture the background pass; use fixed lighting; reject transparent/mirror samples in v0.1 |
| Calibration error | Use 20-30 checkerboard views; verify RMS and baseline; keep calibration files with the session |
| Time / coursework | Limit the pilot to four weeks |
