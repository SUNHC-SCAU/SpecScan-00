# Electronics and controls - SpecScan v0.1

Design-stage module-level electronics. There is no custom PCB, enclosure or
safety-rated circuit in v0.1. The turntable is driven by an ESP32-S3 through a
TMC2209 and a NEMA17; the two cameras are USB devices connected to the host.

![System architecture](schematic/system_architecture.png)

## System architecture

- **Host**: laptop or optional Raspberry Pi. Runs calibration, capture and
  point-cloud processing. Cameras and the ESP32 are USB devices.
- **Cameras**: two USB UVC colour cameras, fixed exposure/white balance, fixed
  focus, rigidly mounted on the camera bar. A powered USB hub is recommended.
- **Turntable controller**: ESP32-S3-DevKitC-1. Receives JSON lines over USB
  serial, drives STEP/DIR/EN to a TMC2209, reads a home switch and an e-stop
  input, and dims the LED bars through a logic-level MOSFET module.
- **Motor**: NEMA17, 1.8 degree, 1/16 microstep, 3200 steps/rev, 0.1125 deg/step.
  Direct drive through an 8 mm shaft and a 608ZZ bearing. Verify torque,
  backlash and runout before trusting angular repeatability.
- **Lighting**: two 12 V LED bars or a ring light; fixed brightness during a
  scan. Disable camera auto-exposure and auto-white-balance.
- **Power**: 12 V 5 A PSU for motor and LED bars; fused. A 5 V buck is optional
  for the ESP32 when USB is not connected. Do not back-feed the USB 5 V rail.

## Pin map (ESP32-S3-DevKitC-1)

| Signal | GPIO | Direction | Notes |
|---|---:|---|---|
| STEP | 4 | output | TMC2209 STEP |
| DIR | 5 | output | TMC2209 DIR |
| EN | 6 | output | TMC2209 EN, active low |
| HOME | 7 | input, pull-up | 0 degree microswitch to GND, active low |
| ESTOP | 8 | input, pull-up | auxiliary e-stop contact to GND, active low |
| LED_PWM | 9 | output | logic-level MOSFET gate, 3.3 V PWM |
| TRIGGER | 10 | output | optional 3.3 V camera trigger pulse |
| 3V3 | 3V3 | power | TMC2209 VIO, logic reference |
| GND | GND | power | common ground |

Verify the exact board pinout before wiring: ESP32-S3 development boards are
not pin-compatible with classic ESP32 boards.

## TMC2209 settings

- Standalone mode, MS1 = MS2 = high for 1/16 microstep if the module follows
  the common TMC2209 pin table; confirm with the module datasheet.
- Set the motor current limit to about 1.0 A RMS for a 1.5 A NEMA17, using the
  module Vref or sense resistors. Do this before connecting the motor.
- TMC2209 EN is active low. The firmware enables the driver only when homing
  or moving; it disables the driver on e-stop.
- Keep motor wires away from the camera cables; use twisted pairs and a common
  star ground.

## Power budget

![Power budget](schematic/power_budget.png)

| Load | Rail | Estimate |
|---|---|---:|
| NEMA17 | 12 V | up to 1.5 A |
| 2 LED bars | 12 V | about 0.84 A |
| ESP32-S3 | 5 V | about 0.2 A |
| 2 USB cameras | 5 V | about 0.5 A each |
| Powered USB hub | 5 V | about 0.3 A overhead |

A 12 V 5 A PSU and a 3 A fuse are adequate for the bench prototype. Measure
the actual motor current with a current limit and the LED bars connected
before choosing the final fuse. The optional 5 V buck must not be paralleled
with the USB 5 V supply.

## Capture timing

1. Send `home`; wait for `homed: true`.
2. For each view: send `move` with the target angle; poll `status` until
   `busy: false`.
3. Wait a short settle time (for example 0.2 s) so vibration and stepper
   ringing decay.
4. Capture the left and right images with the same manual exposure, gain and
   white balance.
5. Repeat at 10 degree increments for 36 views (one full revolution).

The USB cameras are host-triggered; the GPIO trigger output is reserved for a
future hardware-triggered camera pair. For a moving object, rolling-shutter
cameras will distort; SpecScan v0.1 assumes stop-and-capture.

## E-stop and safety

- Wire the e-stop NC contact in the 12 V motor supply, and use an auxiliary
  contact to pull GPIO8 low. The firmware also disables the driver on e-stop.
  The firmware input is a supplementary signal, not a safety-rated function.
- Keep hands, cables and jewellery clear of the rotating turntable. Add a
  simple guard if the scanner is used by other people.
- Use a fused 12 V adapter. Do not connect mains directly.
- It is a student design-stage bench prototype.

## Files

- `schematic/draw_system.py` - regenerates the block diagram and power chart.
- `schematic/system_architecture.png` / `.svg`.
- `schematic/power_budget.png` / `.svg`.
- `firmware/esp32/` - firmware source; see firmware README for build status.
- `hardware/BOM.csv` / `BOM.md` - full bill of materials.
