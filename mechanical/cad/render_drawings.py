#!/usr/bin/env python3
"""Convert CAD SVG exports to cropped PNGs and draw a dimensioned layout."""

from __future__ import annotations

from pathlib import Path

import cairosvg
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[2]
CAD_DIR = ROOT / "mechanical" / "cad"
PART_DIR = CAD_DIR / "parts"
DRAWING_DIR = ROOT / "mechanical" / "drawings"


def crop_white(path: Path, margin: int = 24) -> None:
    image = Image.open(path).convert("RGBA")
    background = Image.new("RGBA", image.size, (255, 255, 255, 255))
    image = Image.alpha_composite(background, image).convert("RGB")
    background = Image.new("RGB", image.size, (255, 255, 255))
    diff = ImageChops.difference(image, background)
    bbox = diff.getbbox()
    if bbox:
        left = max(0, bbox[0] - margin)
        top = max(0, bbox[1] - margin)
        right = min(image.width, bbox[2] + margin)
        bottom = min(image.height, bbox[3] + margin)
        image = image.crop((left, top, right, bottom))
    image.save(path)


def render_svg() -> None:
    sources = {
        CAD_DIR / "rig_assembly.svg": DRAWING_DIR / "rig_assembly.png",
        PART_DIR / "base_plate.svg": DRAWING_DIR / "base_plate.png",
        PART_DIR / "camera_bar.svg": DRAWING_DIR / "camera_bar.png",
        PART_DIR / "turntable_plate.svg": DRAWING_DIR / "turntable_plate.png",
        PART_DIR / "reference_artifact.svg": DRAWING_DIR / "reference_artifact.png",
    }
    for source, target in sources.items():
        if not source.exists():
            continue
        cairosvg.svg2png(url=str(source), write_to=str(target), output_width=1600)
        crop_white(target)
        print("wrote", target)


def draw_layout() -> None:
    fig, (side, top) = plt.subplots(1, 2, figsize=(16.0, 7.0))
    fig.suptitle("SpecScan v0.1 - mechanical layout concept (mm)", fontsize=14)

    # Side view: z horizontal, y vertical.
    side.set_aspect("equal")
    side.set_xlim(-150, 390)
    side.set_ylim(-155, 170)
    side.set_xlabel("z (camera to object), mm")
    side.set_ylabel("y (up), mm")
    side.set_title("Side view")
    side.grid(alpha=0.18)
    side.add_patch(Rectangle((-110, -88), 460, 8, facecolor="#cfd8dc", edgecolor="black"))
    side.add_patch(Rectangle((-100, -80), 40, 220, facecolor="#b0bec5", edgecolor="black"))
    side.add_patch(Rectangle((-60, 70), 54, 20, facecolor="#90a4ae", edgecolor="black"))
    side.add_patch(Rectangle((-6, 60), 12, 40, facecolor="#546e7a", edgecolor="black"))
    side.add_patch(Circle((25, 80), 12, facecolor="#263238", edgecolor="black"))
    side.add_patch(Rectangle((170, -46), 160, 6, facecolor="#455a64", edgecolor="black"))
    side.add_patch(Rectangle((240, -80), 20, 34, facecolor="#78909c", edgecolor="black"))
    side.add_patch(Rectangle((229, -132), 42.3, 40, facecolor="#212121", edgecolor="black"))
    side.add_patch(Rectangle((220, -92), 60, 4, facecolor="#90a4ae", edgecolor="black"))
    side.plot([-6, 6], [80, 80], color="#546e7a", linewidth=2)
    side.plot([-60, -6], [80, 80], color="#90a4ae", linewidth=4)
    side.plot([-80, -80], [-80, 140], color="#607d8b", linewidth=2)
    side.annotate(
        "optical axis, 18 deg down",
        xy=(140, 43),
        xytext=(80, 125),
        arrowprops=dict(arrowstyle="->", color="#e65100"),
        color="#e65100",
        fontsize=9,
    )
    side.plot([25, 250], [80, 6.9], color="#e65100", linewidth=1.2, linestyle="--")
    side.add_patch(Circle((250, 0), 15, facecolor="#ffb74d", edgecolor="black"))
    side.add_patch(Rectangle((238, -42), 24, 12, facecolor="#8d6e63", edgecolor="black"))
    for marker_z in (210, 290):
        side.add_patch(Rectangle((marker_z - 15, -40), 30, 1.5, facecolor="black"))
    side.annotate("sample at y=0", xy=(250, 0), xytext=(285, 45), fontsize=9,
                  arrowprops=dict(arrowstyle="->"))
    side.annotate("marker board on turntable", xy=(210, -39), xytext=(65, -65), fontsize=9,
                  arrowprops=dict(arrowstyle="->"))
    side.annotate("turntable plate top y=-40", xy=(170, -40), xytext=(15, 20), fontsize=9,
                  arrowprops=dict(arrowstyle="->"))
    side.annotate("camera bar at y=+80", xy=(0, 80), xytext=(100, 145), fontsize=9,
                  arrowprops=dict(arrowstyle="->"))
    side.add_patch(FancyArrowPatch((-110, -110), (350, -110), arrowstyle="<->", mutation_scale=12))
    side.text(120, -125, "base 460", ha="center", fontsize=9)
    side.add_patch(FancyArrowPatch((215, 80), (215, 0), arrowstyle="<->", mutation_scale=12, color="#6a1b9a"))
    side.text(225, 35, "y=80", color="#6a1b9a", fontsize=9)
    side.add_patch(FancyArrowPatch((0, -60), (250, -60), arrowstyle="<->", mutation_scale=12, color="#00695c"))
    side.text(120, -75, "nominal working distance 250", color="#00695c", fontsize=9, ha="center")
    side.text(-130, 160, "base: 220 x 460 x 8", fontsize=9)
    side.text(-130, 150, "post: 40 x 40 x 220", fontsize=9)

    # Top view: x horizontal, z vertical.
    top.set_aspect("equal")
    top.set_xlim(-130, 130)
    top.set_ylim(-130, 370)
    top.set_xlabel("x (baseline), mm")
    top.set_ylabel("z (camera to object), mm")
    top.set_title("Top view")
    top.grid(alpha=0.18)
    top.add_patch(Rectangle((-110, -110), 220, 460, facecolor="#eceff1", edgecolor="black"))
    top.add_patch(Rectangle((-20, -100), 40, 40, facecolor="#b0bec5", edgecolor="black"))
    top.add_patch(Rectangle((-80, -6), 160, 12, facecolor="#546e7a", edgecolor="black"))
    for x in (-25, 25):
        top.add_patch(Rectangle((x - 18, -18), 36, 36, facecolor="#263238", edgecolor="black"))
        top.add_patch(Circle((x, 0), 8, facecolor="#90a4ae", edgecolor="black"))
    top.add_patch(Circle((0, 250), 80, facecolor="none", edgecolor="#455a64", linewidth=2))
    top.add_patch(Circle((0, 250), 15, facecolor="#ffb74d", edgecolor="black"))
    for x in (-40, 40):
        for z in (210, 290):
            top.add_patch(Rectangle((x - 15, z - 15), 30, 30, facecolor="none", edgecolor="black", linewidth=1.2))
            top.text(x, z, str((0 if x < 0 else 1) + (0 if z < 250 else 2)), ha="center", va="center", fontsize=8)
    top.annotate("", xy=(-25, 45), xytext=(25, 45), arrowprops=dict(arrowstyle="<->", mutation_scale=12))
    top.text(0, 52, "baseline 50", ha="center", fontsize=9)
    top.annotate("turntable diameter 160", xy=(0, 250), xytext=(75, 315), fontsize=9,
                 arrowprops=dict(arrowstyle="->"))
    top.annotate("four 30 mm ArUco markers", xy=(40, 290), xytext=(55, 195), fontsize=9,
                 arrowprops=dict(arrowstyle="->"))
    top.text(-110, 365, "top view: camera bar at z=0; sample at z=250", fontsize=9)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    target = DRAWING_DIR / "rig_layout.png"
    fig.savefig(target, dpi=180)
    plt.close(fig)
    print("wrote", target)


if __name__ == "__main__":
    DRAWING_DIR.mkdir(parents=True, exist_ok=True)
    render_svg()
    draw_layout()
