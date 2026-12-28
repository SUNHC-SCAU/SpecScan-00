# Firmware - SpecScan v0.1 turntable controller

ESP32-S3 Arduino/PlatformIO source for the single-axis turntable. It accepts
JSON lines over USB serial (115200 baud) and drives a TMC2209 in standalone
mode with STEP/DIR/EN. The host-side protocol is simulated and tested by
`software/tests/test_control.py`.

## Build status

The firmware is source-level design work. Verify it on a bench supply with the
motor disconnected first.

## Commands

| Command | Example | Reply |
|---|---|---|
| Home | `{"cmd":"home"}` | `ok`, `homed`, `busy`, `home` |
| Move | `{"cmd":"move","angle_deg":90}` | `ok`, `queued.angle_deg`, `busy` |
| Status | `{"cmd":"status"}` | `angle_deg`, `homed`, `estop`, `led_pwm`, `busy` |
| LED | `{"cmd":"led","pwm":128}` | `ok`, `led_pwm` |
| Trigger | `{"cmd":"trigger"}` | `trigger`, `count` |
| E-stop | `{"cmd":"estop"}` | `estop: true` |
| Clear e-stop | `{"cmd":"clear_estop"}` | `estop: false` or `estop_still_pressed` |

The host polls `status` until `busy` is false, waits for settling, then captures
the stereo pair. The turntable moves in 0.1125 degree steps at 1/16 microstep
(3200 steps/rev).

## Pin map

See [`../electronics/README.md`](../electronics/README.md). The firmware uses
GPIO 4 STEP, 5 DIR, 6 EN (active low), 7 HOME (active low), 8 ESTOP (active
low), 9 LED PWM and 10 TRIGGER.

## Bring-up checklist

1. Set TMC2209 microstepping and current limit with the motor disconnected.
2. Verify the 3.3 V logic level and common ground.
3. Confirm the home switch closes at the desired 0 degree position and that
   the homing direction is negative. Reverse DIR if the mechanism is mirrored.
4. Test at low current with the belt/load removed; check motor direction, home
   repeatability and e-stop cutoff.
5. Only then connect the turntable and run a slow full revolution.

## Safety

The e-stop switch is wired in the 12 V motor supply and also read by GPIO8.
The firmware e-stop is a supplementary signal and is not safety-rated. Keep
hands clear of the rotating stage and use a fused 12 V supply.
