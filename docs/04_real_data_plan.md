# 04 — Real data, reference measurements and laboratory leads

This document lists public datasets, SCAU laboratory leads and a validation
sequence for moving SpecScan v0.1 from synthetic tests to real measurements.

## Public datasets

### TIP3D V2

- TIP3D: An In-the-Wild Benchmark Dataset For 3D-Reconstruction Of Tiny
  Industrial Parts, V2 (37 miniature industrial parts).
- Licence CC BY 4.0; DOI [10.5281/zenodo.22771386](https://doi.org/10.5281/zenodo.22771386).
- Six images from `G-TS-O-HI-7` are included in `data/tip3d/`; the source zip
  was checked (23 MB, MD5 `4a85f0abdeed87b2adabb8627163c865`).
- Each view has four 25 mm ArUco markers. The two calibrated Logitech C920
  cameras are on opposite sides of the platform (about 178 degrees apart), so
  the data is used for marker/scale consistency rather than a parallel-stereo
  benchmark.
- The laser-scan ground-truth PLY is not included. The published comparison
  scripts apply per-axis scaling and ICP; they provide a shape benchmark rather
  than a fixed-frame dimensional reference. Absolute dimensions need an
  independent reference (CMM, caliper or measured artifact); the 25 mm markers
  provide the scale chain.
- Use cases: real-image calibration-to-point-cloud pipeline, surface failure
  modes (rough, glossy, metallic, transparent) and shape comparisons.

### YCB

- YCB Object and Model Set: 77 objects in five categories.
- Official tables list mass and principal dimensions; files are not bundled.
- Licence: data CC BY 4.0, code MIT.
- Use cases: real-object texture/shape tests and coarse dimension checks.
  Principal dimensions are not a complete surface reference.
- Links: <https://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/> and
  <https://www.ri.cmu.edu/pub_files/2015/8/ycb_journal_v26.pdf>.

### OmniObject3D

- Real scanned objects, CC BY 4.0.
- Optional supplement for texture and geometry tests; without CMM-grade
  dimension references.
- Page: <https://github.com/omniobject3d/omniobject3d>.

## SCAU laboratory leads

These are public leads for a small validation.

- **基础实验与实践训练中心 (Basic Experiment and Practice Training Center)** —
  coordinate measuring machine, image measuring machine, 3D printers and
  scanners, optical scanning and reverse engineering. Page:
  <https://syjxzx.scau.edu.cn/>; related paper:
  <https://agri.nais.net.cn/literature/casdd/BE75335D-46E6-4FC3-9E9C-07675CD746EA.html>.
- **农学院 CT laboratory** — industrial and micro-CT systems; approval page:
  <http://sthjj.gz.gov.cn/gkmlpt/content/9/9762/post_9762298.html>.
- **热带亚热带昆虫博物馆 (Insect Museum)** — about 500,000 insect specimens;
  introduction: <https://www.scau.edu.cn/2025/0225/c18787a399823/page.htm>.
- **工程学院 (College of Engineering)** — agricultural machinery and
  reverse-engineering work; see the training-center paper above.
- **材料与能源学院 (College of Materials and Energy)** — shared test platform;
  page: <https://cme.scau.edu.cn/_s106/sysjs/list.psp>.
- **测试中心 / 大型仪器共享平台 (Test Center and shared-instrument platform)**
  — analysis and instrument access; service page:
  <https://cszx.scau.edu.cn/2025/1106/c18862a421510/page.htm>.
- **动物科学学院 / 广东省畜禽种质资源库** — optional lead for rigid biological
  specimens; introduction:
  <https://www.scau.edu.cn/2025/0225/c18787a399818/page.psp>.

Contact and access rules should be confirmed through the relevant public page
or office before any visit.

## Validation sequence

1. **Public real images**: run the TIP3D marker/scale chain and shape
   comparison on 3–5 samples, recording alignment settings and failures.
2. **Reference artifact**: print the repository reference artifact, measure it
   with a CMM or calibrated caliper, and scan it three times.
3. **Laboratory samples**: obtain 5–10 rigid parts or specimens from one or two
   laboratories, with an independent reference measurement and written data-use
   permission.
4. **Repeatability and records**: scan each sample at least three times; retain
   raw images, calibration, reconstructed clouds, reference values, failures and
   operator notes.
5. **Report**: publish the first real-data measurement report with instrument
   uncertainty and scanner repeatability reported separately.

## Data handling

- Obtain written permission before using laboratory, museum or company samples,
  images or reference data.
- Publication excludes personal data, unpublished specimens and confidential
  parts.
- Keep dataset attribution with redistributed files (TIP3D CC BY 4.0; YCB data
  CC BY 4.0; OmniObject3D CC BY 4.0).
- Follow the owning institution's rules for specimen handling, radiation or
  biological safety and publication.
