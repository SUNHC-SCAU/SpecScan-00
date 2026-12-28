# Firmware build and bench status

## Current status

The ESP32-S3 firmware is provided as Arduino/PlatformIO source. It has **not**
been compiled or run on hardware in this repository. The host-side JSON
protocol and soft limits are exercised by the CPU simulator test
`software/tests/test_control.py`.

## Simulator coverage

- JSON-lines command semantics in the host simulator: home, move, status,
  limits, e-stop, clear e-stop, LED and trigger.
- The intended GPIO map and power/ground architecture are documented in
  `electronics/README.md` and `firmware/README.md`.

## Pending hardware checks

- ArduinoJson 7 and AccelStepper compilation against the current ESP32 core;
- TMC2209 microstep/current settings;
- home switch polarity, repeatability and direction;
- e-stop input and 12 V motor-rail cutoff;
- USB serial reliability and latency;
- any thermal, vibration or electromagnetic behavior.

## Bench order

1. Measure the motor supply with a current-limited bench PSU and the motor
   disconnected.
2. Verify the TMC2209 current limit and microstep pins.
3. Connect one motor phase pair at a time and check direction.
4. Verify the home switch and e-stop before loading the turntable.
5. Record the actual steps/rev, home repeatability and backlash. These become
   the calibration inputs for the scan software.
