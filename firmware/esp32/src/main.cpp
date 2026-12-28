// SpecScan v0.1 turntable controller.
//
// JSON lines over USB serial at 115200 baud.  This is a design-stage firmware
// image; the host-side protocol is tested by software/tests/test_control.py,
// but the image has not been compiled or run on hardware in this repository.

#include <Arduino.h>
#include <AccelStepper.h>
#include <ArduinoJson.h>

static constexpr int PIN_STEP = 4;
static constexpr int PIN_DIR = 5;
static constexpr int PIN_EN = 6;       // TMC2209 EN, active low
static constexpr int PIN_HOME = 7;     // active low, INPUT_PULLUP
static constexpr int PIN_ESTOP = 8;    // active low, INPUT_PULLUP
static constexpr int PIN_LED = 9;      // MOSFET PWM
static constexpr int PIN_TRIGGER = 10; // optional camera trigger

static constexpr long STEPS_PER_REV = 3200;  // 1/16 microstep, 1.8 deg motor
static constexpr float MOVE_SPEED_STEPS_S = 800.0f;
static constexpr float MOVE_ACCEL_STEPS_S2 = 1600.0f;
static constexpr float HOME_SPEED_STEPS_S = 200.0f;
static constexpr float HOME_ACCEL_STEPS_S2 = 400.0f;

AccelStepper stepper(AccelStepper::DRIVER, PIN_STEP, PIN_DIR);

bool homed = false;
bool estop = false;
bool busy = false;
int led_pwm = 0;
float target_angle_deg = 0.0f;

void enable_motor(bool enable) {
  digitalWrite(PIN_EN, enable ? LOW : HIGH);
}

float angle_deg() {
  return static_cast<float>(stepper.currentPosition()) * 360.0f / STEPS_PER_REV;
}

bool estop_pressed() {
  return digitalRead(PIN_ESTOP) == LOW;
}

void fill_status(JsonDocument &out, bool ok) {
  out["ok"] = ok;
  out["angle_deg"] = angle_deg();
  out["homed"] = homed;
  out["estop"] = estop;
  out["led_pwm"] = led_pwm;
  out["busy"] = busy;
}

void reply(JsonDocument &out) {
  serializeJson(out, Serial);
  Serial.println();
}

void reply_error(const char *message) {
  JsonDocument out;
  fill_status(out, false);
  out["error"] = message;
  reply(out);
}

void enter_estop() {
  estop = true;
  busy = false;
  stepper.stop();
  enable_motor(false);
}

void handle_home() {
  if (estop_pressed()) {
    enter_estop();
    reply_error("estop_active");
    return;
  }
  enable_motor(true);
  homed = false;
  busy = true;
  stepper.setMaxSpeed(HOME_SPEED_STEPS_S);
  stepper.setAcceleration(HOME_ACCEL_STEPS_S2);
  stepper.setCurrentPosition(0);
  stepper.moveTo(-(STEPS_PER_REV + STEPS_PER_REV / 2));
  const unsigned long start = millis();
  while (digitalRead(PIN_HOME) == HIGH) {
    if (estop_pressed() || millis() - start > 8000UL) {
      stepper.stop();
      enable_motor(false);
      busy = false;
      if (estop_pressed()) {
        enter_estop();
        reply_error("estop_active");
      } else {
        reply_error("home_timeout");
      }
      return;
    }
    stepper.run();
  }
  stepper.stop();
  stepper.setCurrentPosition(0);
  homed = true;
  busy = false;
  stepper.setMaxSpeed(MOVE_SPEED_STEPS_S);
  stepper.setAcceleration(MOVE_ACCEL_STEPS_S2);
  JsonDocument out;
  fill_status(out, true);
  out["home"] = "found";
  reply(out);
}

void handle_move(float requested_deg) {
  if (estop_pressed()) {
    enter_estop();
    reply_error("estop_active");
    return;
  }
  if (!homed) {
    reply_error("not_homed");
    return;
  }
  target_angle_deg = constrain(requested_deg, 0.0f, 360.0f);
  long target_steps = lround(target_angle_deg / 360.0f * STEPS_PER_REV);
  enable_motor(true);
  stepper.setMaxSpeed(MOVE_SPEED_STEPS_S);
  stepper.setAcceleration(MOVE_ACCEL_STEPS_S2);
  stepper.moveTo(target_steps);
  busy = true;
  JsonDocument out;
  fill_status(out, true);
  out["queued"]["angle_deg"] = target_angle_deg;
  reply(out);
}

void handle_command(JsonDocument &doc) {
  const char *cmd = doc["cmd"] | "";
  JsonDocument out;
  if (estop_pressed()) {
    enter_estop();
  }
  if (strcmp(cmd, "status") == 0) {
    fill_status(out, true);
    reply(out);
    return;
  }
  if (strcmp(cmd, "home") == 0) {
    handle_home();
    return;
  }
  if (strcmp(cmd, "move") == 0) {
    handle_move(doc["angle_deg"] | angle_deg());
    return;
  }
  if (strcmp(cmd, "led") == 0) {
    led_pwm = constrain(int(doc["pwm"] | 0), 0, 255);
    analogWrite(PIN_LED, led_pwm);
    fill_status(out, true);
    reply(out);
    return;
  }
  if (strcmp(cmd, "trigger") == 0) {
    digitalWrite(PIN_TRIGGER, HIGH);
    delayMicroseconds(10);
    digitalWrite(PIN_TRIGGER, LOW);
    out["ok"] = true;
    out["trigger"] = "pulse_10us";
    out["count"] = 1;
    reply(out);
    return;
  }
  if (strcmp(cmd, "estop") == 0) {
    enter_estop();
    fill_status(out, true);
    reply(out);
    return;
  }
  if (strcmp(cmd, "clear_estop") == 0) {
    if (estop_pressed()) {
      reply_error("estop_still_pressed");
      return;
    }
    estop = false;
    fill_status(out, true);
    reply(out);
    return;
  }
  reply_error("unknown_cmd");
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_STEP, OUTPUT);
  pinMode(PIN_DIR, OUTPUT);
  pinMode(PIN_EN, OUTPUT);
  pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_TRIGGER, OUTPUT);
  pinMode(PIN_HOME, INPUT_PULLUP);
  pinMode(PIN_ESTOP, INPUT_PULLUP);
  digitalWrite(PIN_EN, HIGH);
  digitalWrite(PIN_TRIGGER, LOW);
  analogWrite(PIN_LED, 0);
  stepper.setMaxSpeed(MOVE_SPEED_STEPS_S);
  stepper.setAcceleration(MOVE_ACCEL_STEPS_S2);
  Serial.println("{\"ok\":true,\"ready\":true,\"firmware\":\"specscan-turntable-0.1\"}");
}

void loop() {
  if (estop_pressed() && !estop) {
    enter_estop();
  }
  if (!estop) {
    busy = stepper.isRunning();
    stepper.run();
    busy = stepper.isRunning();
  } else {
    busy = false;
  }
  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length() == 0) {
      return;
    }
    JsonDocument doc;
    DeserializationError error = deserializeJson(doc, line);
    if (error) {
      reply_error("invalid_json");
      return;
    }
    handle_command(doc);
  }
}

