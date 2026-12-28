# Reference artifact measurement sheet

Part: `mechanical/cad/parts/reference_artifact.stl`  
Material / process: PETG or PLA FDM print; record printer, layer height and
orientation.  
Purpose: obtain a real, independently measured sample for the SpecScan
comparison. This sheet is **blank** until the user prints and measures the part.

## Nominal geometry

| Feature | Nominal |
|---|---:|
| Overall length X | 60.0 mm |
| Overall width Z | 40.0 mm |
| Base height Y | 20.0 mm |
| Overall height Y | 35.0 mm |
| Boss diameter | 20.0 mm |
| Boss height (above base) | 15.0 mm |
| Step block length X | 30.0 mm |
| Step block width Z | 20.0 mm |
| Step block height (above base) | 10.0 mm |
| Through-hole diameter | 8.0 mm |
| Boss centre to hole centre, X offset | 15.0 mm |
| Boss centre to hole centre, Z offset | 15.0 mm |

The CAD nominal values are not the printed values. Measure the printed part
before scanning it.

## Reference measurement record

Instrument (CMM / caliper / other): ____________________  
Instrument resolution / calibration status: ____________________  
Operator: ____________________  
Date / room temperature: ____________________  
Orientation / support: ____________________  

| Feature | Nominal | Instrument | Repeat 1 | Repeat 2 | Repeat 3 | Mean | Deviation from nominal | Notes |
|---|---:|---|---:|---:|---:|---:|---:|---|
| Overall X | 60.0 | | | | | | | |
| Overall Z | 40.0 | | | | | | | |
| Base height | 20.0 | | | | | | | |
| Overall height | 35.0 | | | | | | | |
| Boss diameter | 20.0 | | | | | | | |
| Boss height | 15.0 | | | | | | | |
| Step length X | 30.0 | | | | | | | |
| Step width Z | 20.0 | | | | | | | |
| Step height | 10.0 | | | | | | | |
| Through-hole diameter | 8.0 | | | | | | | |

## Scan comparison

After the reference record is complete:

1. Place the artifact on the turntable nest; check that it is stable and that
   the markers are visible in every view.
2. Run the 36-view (10 degree) stereo capture with fixed exposure and lighting.
3. Segment the object in the marker-board frame and measure its oriented
   bounding box and the features above.
4. Compare scanner values with the reference column, not the CAD nominal.
5. Record failures: missing views, occluded markers, specular highlights,
   segmentation loss, drift, marker detection failures.

Report the instrument uncertainty and the scanner repeatability separately. A
caliper reading is a reference value for this student project.
