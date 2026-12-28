#!/usr/bin/env python3
"""Capture a stop-and-capture stereo turntable session.

Hardware-dependent script: two UVC cameras and the ESP32 turntable must be
connected. This script has not been exercised on hardware in this repository.
Use fixed camera settings; automatic exposure/white balance will break
repeatability. Some UVC cameras ignore OpenCV settings and need v4l2-ctl or the
vendor utility.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import cv2

from specscan.control import SerialTurntable


def _configure(camera, width: int, height: int, exposure=None, gain=None, white_balance=None):
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    camera.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
    camera.set(cv2.CAP_PROP_AUTO_WB, 0.0)
    if exposure is not None:
        camera.set(cv2.CAP_PROP_EXPOSURE, exposure)
    if gain is not None:
        camera.set(cv2.CAP_PROP_GAIN, gain)
    if white_balance is not None:
        camera.set(cv2.CAP_PROP_WB_TEMPERATURE, white_balance)


def _wait_idle(table, timeout_s: float = 10.0) -> dict:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        status = table.send({"cmd": "status"})
        if not status.get("busy"):
            return status
        time.sleep(0.05)
    raise RuntimeError("turntable did not become idle")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--left-device", type=int, default=0)
    parser.add_argument("--right-device", type=int, default=1)
    parser.add_argument("--port", required=True, help="ESP32 serial port, for example /dev/ttyACM0")
    parser.add_argument("--views", type=int, default=36)
    parser.add_argument("--step-deg", type=float, default=10.0)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=800)
    parser.add_argument("--exposure", type=float, default=None)
    parser.add_argument("--gain", type=float, default=None)
    parser.add_argument("--white-balance", type=float, default=None)
    parser.add_argument("--settle-s", type=float, default=0.2)
    parser.add_argument("--out-dir", default="data/session")
    parser.add_argument("--background", action="store_true",
                        help="Capture the empty turntable as background_left/right.png; remove the sample first.")
    args = parser.parse_args()

    left = cv2.VideoCapture(args.left_device)
    right = cv2.VideoCapture(args.right_device)
    if not left.isOpened() or not right.isOpened():
        raise SystemExit("Could not open both cameras")
    _configure(left, args.width, args.height, args.exposure, args.gain, args.white_balance)
    _configure(right, args.width, args.height, args.exposure, args.gain, args.white_balance)
    table = SerialTurntable(args.port)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    session = {
        "views": args.views,
        "step_deg": args.step_deg,
        "camera": {
            "left_device": args.left_device,
            "right_device": args.right_device,
            "width": args.width,
            "height": args.height,
            "exposure": args.exposure,
            "gain": args.gain,
            "white_balance": args.white_balance,
        },
        "captures": [],
    }
    try:
        home = table.send({"cmd": "home"})
        if not home.get("ok") or not home.get("homed"):
            raise RuntimeError(f"homing failed: {home}")
        for index in range(args.views):
            angle = index * args.step_deg
            reply = table.send({"cmd": "move", "angle_deg": angle})
            if not reply.get("ok"):
                raise RuntimeError(f"move failed at {angle} deg: {reply}")
            _wait_idle(table)
            if args.settle_s > 0:
                time.sleep(args.settle_s)
            l_ok, l_frame = left.read()
            r_ok, r_frame = right.read()
            if not (l_ok and r_ok):
                raise RuntimeError(f"camera read failed at view {index}")
            view_dir = out / f"view_{index:03d}"
            view_dir.mkdir(parents=True, exist_ok=True)
            if args.background:
                cv2.imwrite(str(view_dir / "background_left.png"), l_frame)
                cv2.imwrite(str(view_dir / "background_right.png"), r_frame)
            else:
                cv2.imwrite(str(view_dir / "left.png"), l_frame)
                cv2.imwrite(str(view_dir / "right.png"), r_frame)
            session["captures"].append({"view": index, "angle_deg": angle, "timestamp": time.time()})
            print(f"captured view {index:03d} at {angle:.1f} deg")
    finally:
        table.close()
        left.release()
        right.release()
    session["background"] = bool(args.background)
    filename = "session_background.json" if args.background else "session.json"
    (out / filename).write_text(json.dumps(session, indent=2), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
