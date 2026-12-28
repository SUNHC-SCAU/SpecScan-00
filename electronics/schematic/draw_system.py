#!/usr/bin/env python3
"""Draw the SpecScan electronics block diagram and power budget."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def draw_architecture() -> None:
    fig, ax = plt.subplots(figsize=(11.5, 6.0))
    ax.set_xlim(0, 15.5)
    ax.set_ylim(0, 9)
    ax.axis("off")
    ax.set_title("SpecScan v0.1 - control and data architecture", fontsize=14)

    def box(x, y, w, h, title, detail, color):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor="#263238", linewidth=1.2))
        ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="top", fontsize=10, weight="bold")
        ax.text(x + w / 2, y + h / 2 - 0.12, detail, ha="center", va="center", fontsize=8.5)

    def arrow(x1, y1, x2, y2, text="", color="#263238", style="-|>"):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=12, color=color, linewidth=1.2))
        if text:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.22, text, ha="center", fontsize=8, color=color)

    box(0.3, 6.5, 3.0, 1.5, "Host", "laptop / optional Pi\nPython + OpenCV", "#e3f2fd")
    box(4.5, 6.5, 3.0, 1.5, "USB hub", "2 cameras + ESP32", "#e8eaf6")
    box(8.9, 7.0, 2.8, 1.0, "Camera L", "USB UVC", "#e0f2f1")
    box(8.9, 5.8, 2.8, 1.0, "Camera R", "USB UVC", "#e0f2f1")
    box(4.5, 3.6, 3.0, 1.7, "ESP32-S3", "USB serial JSON lines\nSTEP / DIR / EN / HOME / ESTOP", "#fff3e0")
    box(8.9, 3.9, 2.4, 1.2, "TMC2209", "1/16 microstep\n1.0 A RMS target", "#fce4ec")
    box(12.3, 3.9, 2.4, 1.2, "NEMA17", "turntable", "#f3e5f5")
    box(8.9, 1.9, 2.4, 1.0, "LED bars", "12 V / MOSFET PWM", "#fffde7")
    box(4.5, 1.5, 3.0, 1.0, "Home + e-stop", "microswitch / NC contact", "#eceff1")

    arrow(3.3, 7.25, 4.5, 7.25, "USB")
    arrow(7.5, 7.4, 8.9, 7.5, "USB")
    arrow(7.5, 6.9, 8.9, 6.3, "USB")
    arrow(6.0, 6.5, 6.0, 5.3, "USB serial")
    arrow(7.5, 4.6, 8.9, 4.5, "STEP/DIR/EN")
    arrow(11.3, 4.5, 12.3, 4.5)
    arrow(7.5, 4.1, 8.9, 2.4, "PWM")
    arrow(6.0, 2.5, 6.0, 3.6, "home / e-stop")

    ax.text(0.3, 8.45, "Solid arrows: data / control. The e-stop NC contact also cuts the 12 V motor rail in hardware.", fontsize=8.5)
    ax.text(0.3, 0.7, "Power: fused 12 V 5 A PSU, optional 5 V buck and powered USB hub; see power_budget.png and the README.", fontsize=8.5)
    fig.tight_layout()
    fig.savefig(OUT / "system_architecture.png", dpi=170)
    fig.savefig(OUT / "system_architecture.svg")
    plt.close(fig)


def draw_power() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    labels = ["NEMA17\n12 V", "2 LED bars\n12 V", "ESP32\n5 V", "2 cameras\n5 V", "USB hub\n5 V"]
    currents = [1.5, 0.84, 0.2, 1.0, 0.3]
    rails = ["12 V", "12 V", "5 V", "5 V", "5 V"]
    colors = ["#5c6bc0", "#fbc02d", "#26a69a", "#42a5f5", "#90a4ae"]
    bars = ax.bar(labels, currents, color=colors)
    ax.set_ylabel("Typical / conservatively high current (A)")
    ax.set_title("SpecScan v0.1 power budget (bench estimate)")
    ax.grid(axis="y", alpha=0.25)
    for bar, value, rail in zip(bars, currents, rails):
        ax.text(bar.get_x() + bar.get_width() / 2, value + 0.04, f"{value:.2f} A\n{rail}", ha="center", fontsize=8)
    ax.set_ylim(0, 1.9)
    fig.tight_layout()
    fig.savefig(OUT / "power_budget.png", dpi=170)
    fig.savefig(OUT / "power_budget.svg")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw_architecture()
    draw_power()
    print("wrote system architecture and power budget")
