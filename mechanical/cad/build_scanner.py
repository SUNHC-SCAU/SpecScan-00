#!/usr/bin/env python3
"""CadQuery model of the SpecScan v0.1 bench scanner.

Coordinate convention
---------------------
* x: left-right (stereo baseline).
* y: vertical, positive up.
* z: camera-to-object direction.

All dimensions are millimetres.  This is a design-stage packaging concept for
mechanical review.  The optical axes are pitched 18 degrees downward to view
the turntable markers.
"""

from __future__ import annotations

from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
CAD_DIR = ROOT / "mechanical" / "cad"
PART_DIR = CAD_DIR / "parts"
DRAWING_DIR = ROOT / "mechanical" / "drawings"

WORKING_DISTANCE_MM = 250.0
CAMERA_BAR_Y = 80.0
BASELINE_MM = 50.0
TURNTABLE_Z = 250.0


def box(x: float, y: float, z: float, center=(0.0, 0.0, 0.0)):
    return cq.Workplane("XY").box(x, y, z).translate(center)


def cut_cylinder(part, radius: float, height: float, center, direction):
    cylinder = cq.Solid.makeCylinder(
        radius, height, cq.Vector(*center), cq.Vector(*direction)
    )
    return part.cut(cq.Workplane().add(cylinder))


def add_cylinder(part, radius: float, height: float, center, direction):
    cylinder = cq.Solid.makeCylinder(
        radius, height, cq.Vector(*center), cq.Vector(*direction)
    )
    return part.union(cq.Workplane().add(cylinder))


def base_plate():
    part = box(220, 8, 460, (0, -84, 120))
    for x in (-15, 15):
        for z in (-95, -65):
            part = cut_cylinder(part, 2.6, 40, (x, -100, z), (0, 1, 0))
    part = cut_cylinder(part, 11.0, 40, (0, -100, TURNTABLE_Z), (0, 1, 0))
    for x in (-25, 25):
        for z in (TURNTABLE_Z - 25, TURNTABLE_Z + 25):
            part = cut_cylinder(part, 1.7, 40, (x, -100, z), (0, 1, 0))
    return part


def post():
    part = box(40, 220, 40, (0, 30, -80))
    # Front pocket for the arm tongue.
    part = part.cut(box(10, 100, 20, (0, 80, -70)))
    # Three clamp positions.
    for y in (60, 80, 100):
        part = cut_cylinder(part, 3.0, 40, (-20, y, -70), (1, 0, 0))
    # Four blind mounting holes from the base.
    for x in (-15, 15):
        for z in (-95, -65):
            part = cut_cylinder(part, 2.6, 20, (x, -80, z), (0, 1, 0))
    return part


def arm():
    beam = box(40, 20, 54, (0, 80, -33))
    flange = box(40, 40, 6, (0, 80, -9))
    tongue = box(10, 20, 20, (0, 80, -70))
    part = beam.union(flange).union(tongue)
    # Clamp hole through the tongue.
    part = cut_cylinder(part, 3.0, 20, (-10, 80, -70), (1, 0, 0))
    # Four flange holes toward the camera bar.
    for x in (-15, 15):
        for y in (65, 95):
            part = cut_cylinder(part, 2.2, 25, (x, y, -20), (0, 0, 1))
    return part


def camera_bar():
    part = box(160, 40, 12, (0, CAMERA_BAR_Y, 0))
    for x in (-25, 25):
        for y in (CAMERA_BAR_Y - 14, CAMERA_BAR_Y + 14):
            for dx in (-14, 14):
                part = cut_cylinder(part, 2.0, 30, (x + dx, y, -15), (0, 0, 1))
    # Blind holes from the back for the arm flange.
    for x in (-15, 15):
        for y in (65, 95):
            part = cut_cylinder(part, 2.2, 8, (x, y, -6), (0, 0, 1))
    return part


def camera_plate():
    part = box(44, 44, 4)
    part = cut_cylinder(part, 8.0, 10, (0, 0, -5), (0, 0, 1))
    for x in (-14, 14):
        for y in (-14, 14):
            part = cut_cylinder(part, 1.35, 10, (x, y, -5), (0, 0, 1))
    part = part.rotate((0, 0, 0), (1, 0, 0), 18)
    return part.translate((0, CAMERA_BAR_Y, 25))


def camera_wedge():
    # Side profile in the YZ plane: vertical rear face at z=6, front face
    # parallel to the 18 degree camera plate, 5 mm behind the plate.
    rear = 6.0
    front_center = 18.0
    tan18 = 0.324919696
    y0, y1 = 58.0, 102.0
    z_bottom = front_center + (y0 - CAMERA_BAR_Y) * tan18
    z_top = front_center + (y1 - CAMERA_BAR_Y) * tan18
    wedge = (
        cq.Workplane("YZ")
        .polyline([(y0, rear), (y1, rear), (y1, z_top), (y0, z_bottom)])
        .close()
        .extrude(44)
        .translate((-22, 0, 0))
    )
    return wedge


def turntable_plate():
    part = cq.Workplane().add(
        cq.Solid.makeCylinder(80, 6, cq.Vector(0, -46, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )
    for x in (-40, 40):
        for z in (TURNTABLE_Z - 40, TURNTABLE_Z + 40):
            part = part.cut(box(30.5, 0.6, 30.5, (x, -40.3, z)))
    part = cut_cylinder(part, 20.0, 2.0, (0, -42, TURNTABLE_Z), (0, 1, 0))
    for x in (-10.6, 10.6):
        for z in (TURNTABLE_Z - 10.6, TURNTABLE_Z + 10.6):
            part = cut_cylinder(part, 1.5, 12, (x, -54, z), (0, 1, 0))
    return part


def turntable_hub():
    part = cq.Workplane().add(
        cq.Solid.makeCylinder(20, 34, cq.Vector(0, -80, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )
    part = cut_cylinder(part, 4.0, 50, (0, -86, TURNTABLE_Z), (0, 1, 0))
    part = cut_cylinder(part, 1.5, 30, (-15, -63, TURNTABLE_Z), (1, 0, 0))
    return part


def motor_bracket():
    part = box(60, 4, 60, (0, -90, TURNTABLE_Z))
    part = cut_cylinder(part, 11.0, 10, (0, -96, TURNTABLE_Z), (0, 1, 0))
    for x in (-15.5, 15.5):
        for z in (TURNTABLE_Z - 15.5, TURNTABLE_Z + 15.5):
            part = cut_cylinder(part, 1.7, 10, (x, -96, z), (0, 1, 0))
    for x in (-25, 25):
        for z in (TURNTABLE_Z - 25, TURNTABLE_Z + 25):
            part = cut_cylinder(part, 1.7, 10, (x, -96, z), (0, 1, 0))
    return part


def sample_nest():
    part = cq.Workplane().add(
        cq.Solid.makeCylinder(20, 12, cq.Vector(0, -42, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )
    part = cut_cylinder(part, 12.0, 8.0, (0, -38, TURNTABLE_Z), (0, 1, 0))
    return part


def reference_artifact():
    part = box(60, 20, 40, (0, 10, 0))
    part = add_cylinder(part, 10.0, 15.0, (-15, 20, 0), (0, 1, 0))
    part = part.union(box(30, 10, 20, (15, 25, 0)))
    part = cut_cylinder(part, 4.0, 30, (0, -2, 15), (0, 1, 0))
    return part


def nema17_reference():
    return cq.Workplane("XY").box(42.3, 40, 42.3).translate((0, -112, TURNTABLE_Z))


def shaft_reference():
    return cq.Workplane().add(
        cq.Solid.makeCylinder(4.0, 50.0, cq.Vector(0, -96, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )


def coupling_reference():
    return cq.Workplane().add(
        cq.Solid.makeCylinder(10.0, 12.0, cq.Vector(0, -98, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )


def bearing_reference():
    outer = cq.Workplane().add(
        cq.Solid.makeCylinder(11.0, 7.0, cq.Vector(0, -87.5, TURNTABLE_Z), cq.Vector(0, 1, 0))
    )
    inner = cq.Solid.makeCylinder(4.0, 8.0, cq.Vector(0, -88, TURNTABLE_Z), cq.Vector(0, 1, 0))
    return outer.cut(cq.Workplane().add(inner))


def camera_board_reference():
    part = box(36, 36, 5)
    part = part.rotate((0, 0, 0), (1, 0, 0), 18)
    return part.translate((0, CAMERA_BAR_Y, 20.6))


def _export(part, name: str):
    PART_DIR.mkdir(parents=True, exist_ok=True)
    cq.exporters.export(part, str(PART_DIR / f"{name}.step"))
    cq.exporters.export(part, str(PART_DIR / f"{name}.stl"))
    cq.exporters.export(part, str(PART_DIR / f"{name}.svg"))


def build():
    CAD_DIR.mkdir(parents=True, exist_ok=True)
    PART_DIR.mkdir(parents=True, exist_ok=True)
    DRAWING_DIR.mkdir(parents=True, exist_ok=True)
    parts = {
        "base_plate": base_plate(),
        "post": post(),
        "arm": arm(),
        "camera_bar": camera_bar(),
        "camera_plate": camera_plate(),
        "camera_wedge": camera_wedge(),
        "turntable_plate": turntable_plate(),
        "turntable_hub": turntable_hub(),
        "motor_bracket": motor_bracket(),
        "sample_nest": sample_nest(),
        "reference_artifact": reference_artifact(),
    }
    for name, part in parts.items():
        _export(part, name)

    rig = cq.Assembly(name="SpecScan-v0.1")
    rig.add(base_plate(), name="base_plate_220x460x8", color=cq.Color(0.28, 0.30, 0.33))
    rig.add(post(), name="post_40x40", color=cq.Color(0.55, 0.57, 0.60))
    rig.add(arm(), name="arm_with_clamp_tongue", color=cq.Color(0.62, 0.64, 0.67))
    rig.add(camera_bar(), name="camera_bar_50mm_baseline", color=cq.Color(0.20, 0.28, 0.36))
    for side, x in (("left", -BASELINE_MM / 2), ("right", BASELINE_MM / 2)):
        rig.add(camera_wedge().translate((x, 0, 0)), name=f"camera_wedge_{side}", color=cq.Color(0.30, 0.32, 0.35))
        rig.add(camera_plate().translate((x, 0, 0)), name=f"camera_plate_{side}", color=cq.Color(0.12, 0.12, 0.15))
        rig.add(camera_board_reference().translate((x, 0, 0)), name=f"camera_board_ref_{side}", color=cq.Color(0.08, 0.25, 0.12))
    rig.add(motor_bracket(), name="motor_bracket", color=cq.Color(0.45, 0.47, 0.50))
    rig.add(nema17_reference(), name="nema17_ref", color=cq.Color(0.05, 0.05, 0.05))
    rig.add(coupling_reference(), name="coupling_ref", color=cq.Color(0.65, 0.65, 0.65))
    rig.add(shaft_reference(), name="shaft_8mm_ref", color=cq.Color(0.70, 0.70, 0.72))
    rig.add(bearing_reference(), name="bearing_608zz_ref", color=cq.Color(0.55, 0.55, 0.58))
    rig.add(turntable_hub(), name="turntable_hub", color=cq.Color(0.60, 0.62, 0.65))
    rig.add(turntable_plate(), name="turntable_plate_160mm", color=cq.Color(0.20, 0.22, 0.25))
    rig.add(sample_nest(), name="sample_nest", color=cq.Color(0.75, 0.55, 0.20))
    try:
        rig.save(str(CAD_DIR / "rig_assembly.step"))
    except Exception as exc:
        (CAD_DIR / "assembly_export_error.txt").write_text(str(exc), encoding="utf-8")
    try:
        compound = rig.toCompound()
        cq.exporters.export(compound, str(CAD_DIR / "rig_assembly.svg"))
    except Exception as exc:
        (CAD_DIR / "assembly_svg_error.txt").write_text(str(exc), encoding="utf-8")
    print(f"Built {len(parts)} part families in {PART_DIR}")


if __name__ == "__main__":
    build()
