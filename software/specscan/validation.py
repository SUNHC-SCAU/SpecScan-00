"""Benchmark and validation report assembly."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .tip3d import (
    TIP3D_DICTIONARY,
    TIP3D_MARKER_IDS,
    TIP3D_DISTRIBUTIONS,
    load_tip3d_pair,
    validate_sample,
)
from .calibration import synthetic_calibration_benchmark, synthetic_stereo_benchmark
from .config import default_rig
from .markers import detect_markers, draw_detections
from .render import random_texture, render_textured_plane_pair
from .report import write_html_report, write_json
from .stereo import crop_cloud, point_cloud_from_stereo


def run_synthetic_plane_check() -> dict:
    """Measure a textured plane at a known depth with the stereo pipeline."""

    rig = default_rig()
    depth_mm = 250.0
    texture = random_texture(512, seed=7)
    left, right = render_textured_plane_pair(
        rig,
        texture,
        np.eye(3),
        np.array([rig.baseline_mm / 2.0, 0.0, depth_mm]),
        size_mm=80.0,
        seed=11,
    )
    cloud, _, _ = point_cloud_from_stereo(
        rig, left, right, num_disparities=320, block_size=5
    )
    cropped = crop_cloud(
        cloud, x_range=(0.0, 50.0), y_range=(-30.0, 30.0), z_range=(200.0, 300.0)
    )
    points = np.asarray(cropped.points, dtype=np.float64)
    central = points[(np.abs(points[:, 0] - 25.0) < 30.0) & (np.abs(points[:, 1]) < 30.0)]
    return {
        "expected_z_mm": depth_mm,
        "n_central_points": int(len(central)),
        "median_z_mm": float(np.median(central[:, 2])),
        "mean_abs_error_mm": float(np.mean(np.abs(central[:, 2] - depth_mm))),
    }


def run_synthetic_benchmarks(calibration_views: int = 30, stereo_views: int = 20) -> dict:
    return {
        "intrinsic_calibration": synthetic_calibration_benchmark(n_views=calibration_views),
        "stereo_calibration": synthetic_stereo_benchmark(n_views=stereo_views),
        "plane_depth": run_synthetic_plane_check(),
    }


def run_tip3d_validation(data_dir: str | Path) -> dict:
    return validate_sample(data_dir)


def annotate_tip3d(data_dir: str | Path, out_path: str | Path) -> None:
    import cv2

    left, _ = load_tip3d_pair(data_dir, "single")
    detections = detect_markers(left, TIP3D_DICTIONARY, TIP3D_MARKER_IDS)
    annotated = draw_detections(left, detections)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), annotated)


def plot_tip3d_repeatability(real: dict, out_path: str | Path) -> None:
    summary = real.get("summary", {})
    pairs = summary.get("marker_center_distances", {})
    if not pairs:
        return
    keys = list(pairs.keys())
    values = np.array([pairs[key]["values_mm"] for key in keys], dtype=np.float64)
    means = values.mean(axis=1)
    deviations_um = (values - means[:, None]) * 1000.0
    x = np.arange(len(keys))
    width = 0.26
    fig, ax = plt.subplots(figsize=(8.4, 3.6))
    for index, distribution in enumerate(TIP3D_DISTRIBUTIONS[: values.shape[1]]):
        ax.bar(x + (index - 1.5) * width, deviations_um[:, index], width, label=distribution)
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(keys)
    ax.set_xlabel("Marker pair")
    ax.set_ylabel("Deviation from pair mean (µm)")
    ax.set_title("TIP3D marker-board centre distances across three placements")
    ax.legend(frameon=False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def write_validation_outputs(
    out_dir: str | Path,
    data_dir: str | Path,
    *,
    synthetic: dict | None = None,
    real: dict | None = None,
) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"synthetic": synthetic, "real_data": real}
    write_json(out_dir / "validation.json", payload)

    if real is not None:
        annotate_tip3d(data_dir, out_dir / "tip3d_markers.png")
        plot_tip3d_repeatability(real, out_dir / "tip3d_repeatability.png")

    tables: list[dict] = []
    if synthetic:
        calibration = synthetic["intrinsic_calibration"]
        tables.append(
            {
                "heading": "Synthetic intrinsic calibration (30 checkerboard views)",
                "headers": ["Metric", "Value"],
                "rows": [
                    ["Views used", calibration["used_views"]],
                    ["RMS reprojection (px)", f"{calibration['rms_reprojection_px']:.4f}"],
                    ["fx relative error (%)", f"{calibration['fx_rel_error_pct']:.3f}"],
                    ["fy relative error (%)", f"{calibration['fy_rel_error_pct']:.3f}"],
                    ["cx error (px)", f"{calibration['cx_error_px']:.3f}"],
                    ["cy error (px)", f"{calibration['cy_error_px']:.3f}"],
                ],
            }
        )
        stereo = synthetic["stereo_calibration"]
        tables.append(
            {
                "heading": "Synthetic stereo calibration (parallel 50 mm baseline)",
                "headers": ["Metric", "Value"],
                "rows": [
                    ["Views used", stereo["used_views"]],
                    ["RMS reprojection (px)", f"{stereo['rms_reprojection_px']:.4f}"],
                    ["Rotation error (deg)", f"{stereo['rotation_error_deg']:.4f}"],
                    ["Translation error (mm)", f"{stereo['translation_error_mm']:.3f}"],
                    ["Baseline error (mm)", f"{stereo['baseline_error_mm']:.3f}"],
                ],
            }
        )
        if "plane_depth" in synthetic:
            plane = synthetic["plane_depth"]
            tables.append(
                {
                    "heading": "Synthetic SGBM plane depth (80 mm textured plane at 250 mm)",
                    "headers": ["Metric", "Value"],
                    "rows": [
                        ["Central points", plane["n_central_points"]],
                        ["Median z (mm)", f"{plane['median_z_mm']:.3f}"],
                        ["Mean absolute z error (mm)", f"{plane['mean_abs_error_mm']:.3f}"],
                        ["Expected z (mm)", f"{plane['expected_z_mm']:.1f}"],
                    ],
                }
            )
    if real is not None:
        summary = real.get("summary", {})
        tables.append(
            {
                "heading": "TIP3D real-image marker and scale consistency",
                "headers": ["Metric", "Value"],
                "rows": [
                    ["Valid distributions", summary.get("n_distributions_valid")],
                    ["Markers per distribution", summary.get("n_markers_per_distribution")],
                    ["Marker-derived baseline (mm)", f"{summary.get('baseline_mean_mm', float('nan')):.2f}"],
                    ["Baseline std (mm)", f"{summary.get('baseline_std_mm', float('nan')):.3f}"],
                    ["Marker-derived relative rotation (deg)", f"{summary.get('relative_rotation_mean_deg', float('nan')):.2f}"],
                    ["Rotation std (deg)", f"{summary.get('relative_rotation_std_deg', float('nan')):.3f}"],
                    ["Max per-marker rotation deviation (deg)", f"{summary.get('max_marker_rotation_deviation_deg', float('nan')):.3f}"],
                    ["Max per-marker translation deviation (mm)", f"{summary.get('max_marker_translation_deviation_mm', float('nan')):.3f}"],
                    ["Marker edges measured", summary.get("marker_edge_count")],
                    ["Marker edge mean (mm)", f"{summary.get('marker_edge_mean_mm', float('nan')):.3f}"],
                    ["Marker edge range (mm)", f"{summary.get('marker_edge_min_mm', float('nan')):.3f} to {summary.get('marker_edge_max_mm', float('nan')):.3f}"],
                    ["Max |edge - 25 mm| (mm)", f"{summary.get('marker_edge_max_abs_error_mm', float('nan')):.3f}"],
                    ["Max centre-distance std (mm)", f"{summary.get('max_center_distance_std_mm', float('nan')):.3f}"],
                ],
            }
        )
        pair_rows = []
        for pair, values in summary.get("marker_center_distances", {}).items():
            pair_rows.append(
                [
                    pair,
                    f"{values['mean_mm']:.3f}",
                    f"{values['std_mm']:.4f}",
                    f"{values['min_mm']:.3f}",
                    f"{values['max_mm']:.3f}",
                ]
            )
        if pair_rows:
            tables.append(
                {
                    "heading": "Marker-centre distances in the three distributions (mm)",
                    "headers": ["Marker pair", "Mean", "Std", "Min", "Max"],
                    "rows": pair_rows,
                }
            )

    images = []
    if real is not None:
        images.extend(
            [
                {
                    "src": out_dir / "tip3d_markers.png",
                    "caption": "TIP3D sample G-TS-O-HI-7, single placement: detected markers 5-8 (25 mm each).",
                },
                {
                    "src": out_dir / "tip3d_repeatability.png",
                    "caption": "Marker-centre distances are consistent across single, multiple and stacked placements; the bars show deviations from the pair mean in micrometres.",
                },
            ]
        )
    notes = [
        "Status: design-stage validation report.",
        "TIP3D is a real two-camera dataset (CC BY 4.0, DOI 10.5281/zenodo.22771386). Its two cameras are on opposite sides of the platform (about 178 degrees apart), so it validates marker pose and scale registration, not a parallel stereo dense-reconstruction path.",
        "The 25 mm marker size is the scale reference. The marker-edge and marker-centre results are consistency checks on real images.",
        "The synthetic checkerboard and stereo results use a nominal parallel 50 mm baseline with 1280 x 800 images. The physical rig uses an 18 degree downward camera angle and must be calibrated before scanning.",
    ]
    write_html_report(
        out_dir / "validation.html",
        "SpecScan v0.1 validation",
        "Synthetic geometry checks and real-image marker/scale checks for a low-cost small-part 3D scanner.",
        tables,
        images,
        notes,
    )
