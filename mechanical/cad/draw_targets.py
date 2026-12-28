#!/usr/bin/env python3
"""Generate printable ArUco marker and checkerboard calibration sheets."""

from __future__ import annotations

from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from specscan.calibration import checkerboard_texture
from specscan.config import default_board
from specscan.markers import marker_image

ROOT = Path(__file__).resolve().parents[2]
DRAWING_DIR = ROOT / "mechanical" / "drawings"


def make_marker_sheet() -> None:
    board = default_board()
    fig = plt.figure(figsize=(210 / 25.4, 297 / 25.4))
    fig.patch.set_facecolor("white")
    fig.text(
        0.5,
        0.955,
        "SpecScan ArUco markers - DICT_4X4_50, 30 mm",
        ha="center",
        fontsize=14,
    )
    fig.text(
        0.5,
        0.925,
        "Print at 100% on A4. Verify a marker edge is 30.0 mm before assembly.",
        ha="center",
        fontsize=8.5,
    )
    centers_mm = [(60.0, 210.0), (120.0, 210.0), (60.0, 150.0), (120.0, 150.0)]
    marker_mm = 30.0
    for marker_id, (cx, cy) in zip(board.marker_ids, centers_mm):
        left = (cx - marker_mm / 2.0) / 210.0
        bottom = (cy - marker_mm / 2.0) / 297.0
        ax = fig.add_axes([left, bottom, marker_mm / 210.0, marker_mm / 297.0])
        image = marker_image(board.dictionary_name, int(marker_id), 360)
        ax.imshow(image, cmap="gray", vmin=0, vmax=255)
        ax.set_axis_off()
        fig.text(
            cx / 210.0,
            (cy - 23.0) / 297.0,
            f"ID {marker_id}",
            ha="center",
            fontsize=10,
        )
    fig.text(
        0.5,
        0.05,
        "The white A4 paper provides the quiet zone. Keep markers upright; do not mirror.",
        ha="center",
        fontsize=8,
    )
    fig.savefig(DRAWING_DIR / "aruco_markers_A4.pdf")
    fig.savefig(DRAWING_DIR / "aruco_markers_A4.png", dpi=180)
    plt.close(fig)
    print("wrote marker sheet")


def make_checkerboard() -> None:
    texture = checkerboard_texture(9, 6, 90, 1)
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    fig.patch.set_facecolor("white")
    fig.text(
        0.5,
        0.965,
        "SpecScan checkerboard - 9 x 6 squares, 30 mm",
        ha="center",
        fontsize=15,
    )
    fig.text(
        0.5,
        0.94,
        "Print at 100% on A3. Inner corners: 8 x 5. Measure one square with calipers.",
        ha="center",
        fontsize=9,
    )
    left = 45.0 / 420.0
    bottom = 28.5 / 297.0
    width = 330.0 / 420.0
    height = 240.0 / 297.0
    ax = fig.add_axes([left, bottom, width, height])
    ax.imshow(texture, cmap="gray", vmin=0, vmax=255, extent=[0.0, 330.0, 0.0, 240.0], aspect="equal")
    ax.set_axis_off()
    fig.text(
        0.5,
        0.055,
        "Board size 330 x 240 mm including the white border; square size 30.0 mm.",
        ha="center",
        fontsize=8.5,
    )
    fig.savefig(DRAWING_DIR / "checkerboard_A3.pdf")
    fig.savefig(DRAWING_DIR / "checkerboard_A3.png", dpi=120)
    plt.close(fig)
    print("wrote checkerboard")


if __name__ == "__main__":
    DRAWING_DIR.mkdir(parents=True, exist_ok=True)
    make_marker_sheet()
    make_checkerboard()

