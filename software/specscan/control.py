"""Host-side turntable protocol and a deterministic simulator."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field


@dataclass
class TurntableState:
    angle_deg: float = 0.0
    homed: bool = False
    estop: bool = False
    led_pwm: int = 0
    busy: bool = False


class SimTurntable:
    """Serial-protocol-compatible single-axis turntable simulator."""

    def __init__(self, limits_deg: tuple[float, float] = (0.0, 360.0), max_speed_deg_s: float = 120.0):
        self.limits_deg = limits_deg
        self.max_speed_deg_s = float(max_speed_deg_s)
        self.state = TurntableState()
        self._target_deg = 0.0

    def handle(self, command: dict) -> dict:
        cmd = command.get("cmd")
        if self.state.estop and cmd not in {"status", "estop", "clear_estop"}:
            return {"ok": False, "error": "estop_active", **self.status()}
        if cmd == "home":
            self._target_deg = 0.0
            self.state.angle_deg = 0.0
            self.state.homed = True
            self.state.busy = False
            return {"ok": True, **self.status()}
        if cmd == "move":
            angle = float(command.get("angle_deg", self.state.angle_deg))
            self._target_deg = min(max(angle, self.limits_deg[0]), self.limits_deg[1])
            self.state.busy = abs(self._target_deg - self.state.angle_deg) > 1e-9
            return {"ok": True, "queued": {"angle_deg": self._target_deg}, **self.status()}
        if cmd == "trigger":
            return {"ok": True, "trigger": "pulse_10us", "count": 1}
        if cmd == "led":
            self.state.led_pwm = max(0, min(255, int(command.get("pwm", 0))))
            return {"ok": True, **self.status()}
        if cmd == "status":
            return {"ok": True, **self.status()}
        if cmd == "estop":
            self.state.estop = True
            self.state.busy = False
            self._target_deg = self.state.angle_deg
            return {"ok": True, **self.status()}
        if cmd == "clear_estop":
            self.state.estop = False
            return {"ok": True, **self.status()}
        return {"ok": False, "error": f"unknown_cmd:{cmd}"}

    def step(self, dt: float = 0.02) -> None:
        if self.state.estop:
            return
        max_step = self.max_speed_deg_s * dt
        delta = self._target_deg - self.state.angle_deg
        if abs(delta) <= max_step:
            self.state.angle_deg = self._target_deg
            self.state.busy = False
        else:
            self.state.angle_deg += math.copysign(max_step, delta)
            self.state.busy = True

    def status(self) -> dict:
        return {
            "angle_deg": round(self.state.angle_deg, 4),
            "homed": self.state.homed,
            "estop": self.state.estop,
            "led_pwm": self.state.led_pwm,
            "busy": self.state.busy,
        }

    def handle_json(self, line: str) -> str:
        return json.dumps(self.handle(json.loads(line)), ensure_ascii=False)


class SerialTurntable:
    """Thin pyserial wrapper; pyserial is an optional hardware dependency."""

    def __init__(self, port: str, baudrate: int = 115200, timeout: float = 0.5):
        import serial  # imported lazily so CPU tests do not need pyserial

        self._serial = serial.Serial(port, baudrate=baudrate, timeout=timeout)

    def send(self, command: dict) -> dict:
        self._serial.write((json.dumps(command) + "\n").encode("utf-8"))
        line = self._serial.readline().decode("utf-8", errors="replace").strip()
        return json.loads(line) if line else {"ok": False, "error": "no_response"}

    def close(self) -> None:
        self._serial.close()

