# 05 - Customers, value and business hypotheses

> This document is a hypothesis and interview plan.

## Beachhead

Start with **a single SCAU laboratory that measures small rigid specimens**:

- plant/seeds or insect collections;
- animal bone or feed samples;
- materials or 3D-printed test parts;
- teaching or museum specimens.

The first pilot is deliberately local: the user can provide 10-20 samples, a
reference measurement (caliper, image measurement or CMM/CT) and feedback on
whether the report is useful. The goal is a real sample and a real review.

## Value proposition (to be tested)

For a lab that already has a CMM or CT, SpecScan could offer:

- a faster first-pass check;
- a 3D visual/measurement record;
- a low-cost teaching/digitisation workflow.

It is **not** a replacement for a certified CMM, CT or accredited metrology
service. The first question to ask is whether the lab has a recurring
measurement need that is currently slow, inconvenient or undocumented.

## Segments

| Segment | Potential need | Access | Fit for v0.1 |
|---|---|---|---|
| SCAU plant/seed labs | seed size/shape, small organ dimensions | local, student access | high, subject to sample and marker occlusion |
| SCAU insect museum / collection | specimen digitisation for teaching | local, permission required | medium; fragile and complex geometry |
| SCAU materials/engineering labs | printed/machined small parts | local | high; reference CMM/caliper likely available |
| SCAU animal science labs | bone, feed or small specimen measurement | local, biosafety rules | medium |
| External small workshops | quick part checks | cold outreach | lower for a 4-week student pilot |
| Metrology/industrial customers | certified dimensional measurement | procurement, accreditation | out of scope |

## Competition and substitutes

- calibrated calipers and micrometers (cheap, operator-dependent);
- CMM / image measuring machines (trusted, less accessible);
- industrial CT (internal structure, expensive);
- consumer 3D scanners (convenient, limited traceability);
- structured-light scanners (faster dense capture, higher hardware cost).

The v0.1 differentiator is a transparent low-cost workflow with a reference
measurement, background masks, and a reproducible record. Whether that is
valuable must be tested with users.

## Business model hypotheses

- free pilot with a laboratory; the lab provides samples and a reference
  measurement;
- later, a low-cost hardware kit or a service for small labs;
- a teaching package for universities.

The base BOM is about 2,136 RMB excluding a host; this is a cost estimate.

## Key risks

- **Adoption risk**: labs may be satisfied with calipers or already have a
  CMM/CT. Ask how often the need occurs and what they currently do.
- **Marker occlusion**: the v0.1 sample area is about 50 mm; larger or taller
  samples can hide the markers.
- **Surface risk**: transparent, mirror-like, dark or textureless samples are
  hard for stereo.
- **Reference risk**: a caliper is not a certified reference; the lab must
  provide a trustworthy reference and a clear uncertainty statement.
- **Time risk**: the two-person team is also a full-time student team; a
  physical prototype must be scheduled around coursework.
- **Data risk**: specimen images and measurements may require written consent
  and anonymisation.

## First 10 user questions

1. What do you currently measure, and how often?
2. What instrument or reference do you trust, and what is its resolution?
3. What error is acceptable, and what would make the result unusable?
4. Would you provide 5-10 samples and a reference measurement?
5. Would you review a one-page report and tell us what is wrong?
6. How do you currently save and share the result?
7. Would a 3D file or a dimension report be more useful?
8. What are the specimen handling, privacy or publication restrictions?
9. What would you pay for, if anything? (Later question.)
10. Who else in the lab would use it?

The outreach scripts, candidate labs and public contact paths are in
[`04_real_data_plan.md`](04_real_data_plan.md).
