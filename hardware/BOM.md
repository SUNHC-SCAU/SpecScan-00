# Bill of materials - SpecScan v0.1

This is a design-stage budget, not a vendor quote. Prices are rough China-market
estimates in RMB and must be checked before purchase. The host laptop is assumed
to exist; an optional Raspberry Pi is listed separately.

| Category | Estimate (RMB) | Notes |
|---|---:|---|
| Vision (2 USB cameras) | 700 | UVC colour cameras with 6 mm M12 lenses; verify manual exposure and UVC support |
| Control / drive | 291 | ESP32-S3, two TMC2209 (one spare), NEMA17, bearings, shaft, coupling, home switch, e-stop |
| Power / lighting | 335 | 12 V PSU, 5 V buck, fuse, LED bars, MOSFET dimmer, wiring, USB hub |
| Mechanical | 530 | aluminium base, printed parts, turntable plate, fasteners |
| Calibration targets | 80 | A3 checkerboard and A4 ArUco sheet |
| Miscellaneous | 200 | feet, cable ties, small parts, contingency |
| **Base total** | **2,136** | without host |
| Optional host | 600 | Raspberry Pi 4 8 GB, not included in base total |

## Notes

- The printed camera mounts in the CAD are designed around a 36 x 36 mm board
  envelope. Check the actual camera PCB and lens mount before printing.
- The printed parts are PETG or PLA prototypes. The base should be aluminium or
  a stiffened plate; a 220 x 460 mm unsupported printed base will creep.
- The e-stop is wired in the motor supply. The firmware e-stop input is a
  supplementary signal, not a safety-rated circuit.
- No custom PCB, enclosure, calibration certificate or production fixture is
  included in v0.1.
