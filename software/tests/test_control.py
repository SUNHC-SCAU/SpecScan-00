import json

from specscan.control import SimTurntable


def test_turntable_protocol():
    table = SimTurntable()
    assert table.handle({"cmd": "home"})["homed"] is True
    assert table.handle({"cmd": "move", "angle_deg": 90})["ok"] is True
    for _ in range(200):
        table.step()
    assert abs(table.handle({"cmd": "status"})["angle_deg"] - 90.0) < 0.01
    table.handle({"cmd": "move", "angle_deg": 500})
    for _ in range(400):
        table.step()
    assert abs(table.handle({"cmd": "status"})["angle_deg"] - 360.0) < 0.01
    table.handle({"cmd": "estop"})
    assert table.handle({"cmd": "move", "angle_deg": 180})["ok"] is False
    assert json.loads(table.handle_json('{"cmd":"status"}'))["estop"] is True
    table.handle({"cmd": "clear_estop"})
    assert table.handle({"cmd": "led", "pwm": 128})["led_pwm"] == 128

