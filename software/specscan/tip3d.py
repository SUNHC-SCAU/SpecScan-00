"""Real-image validation on the TIP3D two-camera tiny-part dataset."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .config import CameraModel, StereoRig
from .markers import (
    detect_markers,
    marker_center_distances,
    marker_side_lengths,
    relative_pose_from_markers,
    triangulate_marker_corners,
)

TIP3D_DICTIONARY = "DICT_5X5_50"
TIP3D_MARKER_SIZE_MM = 25.0
TIP3D_MARKER_IDS = (5, 6, 7, 8)
TIP3D_DISTRIBUTIONS = ("single", "multiple", "stacked")
TIP3D_DOI = "10.5281/zenodo.22771386"
TIP3D_CITATION = "TIP3D: An In-the-Wild Benchmark Dataset For 3D-Reconstruction Of Tiny Industrial Parts, Zenodo, CC BY 4.0"


def tip3d_cameras() -> tuple[CameraModel, CameraModel]:
    log1 = CameraModel(
        K=np.array(
            [
                [1.42410232e03, 0.0, 9.47742960e02],
                [0.0, 1.42357131e03, 5.33206935e02],
                [0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        ),
        dist=np.array(
            [5.38110649e-02, -3.29032443e-01, -6.84868902e-04, 2.42195457e-04, 4.91790171e-01],
            dtype=np.float64,
        ),
        width=1920,
        height=1080,
    )
    diku = CameraModel(
        K=np.array(
            [
                [1.40435336e03, 0.0, 9.51537118e02],
                [0.0, 1.40573047e03, 5.59304709e02],
                [0.0, 0.0, 1.0],
            ],
            dtype=np.float64,
        ),
        dist=np.array(
            [4.741608e-02, -3.3373809e-01, 1.2895e-03, -1.47438e-03, 5.0022466e-01],
            dtype=np.float64,
        ),
        width=1920,
        height=1080,
    )
    return log1, diku


def load_tip3d_pair(sample_dir: str | Path, distribution: str) -> tuple[np.ndarray, np.ndarray]:
    import cv2

    base = Path(sample_dir) / distribution
    left = cv2.imread(str(base / "frame_log1.png"))
    right = cv2.imread(str(base / "frame_diku.png"))
    if left is None or right is None:
        raise FileNotFoundError(f"Missing TIP3D images under {base}")
    return left, right


def validate_distribution(sample_dir: str | Path, distribution: str) -> dict:
    left_camera, right_camera = tip3d_cameras()
    left_image, right_image = load_tip3d_pair(sample_dir, distribution)
    left_detections = detect_markers(left_image, TIP3D_DICTIONARY, TIP3D_MARKER_IDS)
    right_detections = detect_markers(right_image, TIP3D_DICTIONARY, TIP3D_MARKER_IDS)
    relative = relative_pose_from_markers(
        left_detections,
        right_detections,
        left_camera,
        right_camera,
        TIP3D_MARKER_SIZE_MM,
        max_reproj_px=5.0,
    )
    rig = StereoRig(left=left_camera, right=right_camera, R=relative.R, T=relative.T)
    corners = triangulate_marker_corners(
        left_detections, right_detections, rig, TIP3D_MARKER_SIZE_MM
    )
    sides = marker_side_lengths(corners)
    distances = marker_center_distances(corners)
    centers = {
        int(mid): np.asarray(points, dtype=np.float64).reshape(4, 3).mean(axis=0).tolist()
        for mid, points in corners.items()
    }
    return {
        "distribution": distribution,
        "detected_left_ids": sorted(d.marker_id for d in left_detections),
        "detected_right_ids": sorted(d.marker_id for d in right_detections),
        "relative_pose": {
            "R": relative.R.tolist(),
            "T": relative.T.tolist(),
            "baseline_mm": float(relative.baseline_mm),
            "rotation_deg": float(relative.rotation_deg),
            "per_marker": [
                {
                    "marker_id": row["marker_id"],
                    "left_reproj_px": row["left_reproj_px"],
                    "right_reproj_px": row["right_reproj_px"],
                    "rotation_deviation_deg": row["rotation_deviation_deg"],
                    "translation_deviation_mm": row["translation_deviation_mm"],
                }
                for row in relative.per_marker
            ],
        },
        "marker_side_lengths_mm": {str(k): [float(v) for v in values] for k, values in sides.items()},
        "marker_centers_left_mm": {str(k): v for k, v in centers.items()},
        "marker_center_distances_mm": {f"{a}-{b}": float(v) for (a, b), v in distances.items()},
        "n_markers": len(corners),
    }


def validate_sample(sample_dir: str | Path) -> dict:
    sample_dir = Path(sample_dir)
    results: dict[str, dict] = {}
    for distribution in TIP3D_DISTRIBUTIONS:
        try:
            results[distribution] = validate_distribution(sample_dir, distribution)
        except Exception as exc:  # keep the remaining distributions useful
            results[distribution] = {"error": str(exc)}

    valid = [result for result in results.values() if "relative_pose" in result]
    if not valid:
        return {"sample": sample_dir.name, "error": "No distribution validated", "distributions": results}

    baselines = [r["relative_pose"]["baseline_mm"] for r in valid]
    rotations = [r["relative_pose"]["rotation_deg"] for r in valid]
    per_marker = [
        row for r in valid for row in r["relative_pose"]["per_marker"]
    ]
    marker_edges = [
        edge
        for r in valid
        for values in r["marker_side_lengths_mm"].values()
        for edge in values
    ]
    pairs = sorted({key for r in valid for key in r["marker_center_distances_mm"]})
    pair_summary = {}
    for key in pairs:
        values = np.array([r["marker_center_distances_mm"][key] for r in valid], dtype=np.float64)
        pair_summary[key] = {
            "mean_mm": float(values.mean()),
            "std_mm": float(values.std(ddof=0)),
            "min_mm": float(values.min()),
            "max_mm": float(values.max()),
            "values_mm": values.tolist(),
        }
    edge_array = np.asarray(marker_edges, dtype=np.float64)
    return {
        "sample": sample_dir.name,
        "dataset": {
            "name": "TIP3D V2",
            "doi": TIP3D_DOI,
            "license": "CC BY 4.0",
            "citation": TIP3D_CITATION,
            "dictionary": TIP3D_DICTIONARY,
            "marker_size_mm": TIP3D_MARKER_SIZE_MM,
            "marker_ids": list(TIP3D_MARKER_IDS),
            "note": "Two calibrated Logitech C920 cameras on opposite sides of the platform; the recovered relative rotation is about 178 degrees, so this is not a parallel stereo pair.",
        },
        "distributions": results,
        "summary": {
            "n_distributions_valid": len(valid),
            "n_markers_per_distribution": int(valid[0]["n_markers"]),
            "baseline_mean_mm": float(np.mean(baselines)),
            "baseline_std_mm": float(np.std(baselines, ddof=0)),
            "relative_rotation_mean_deg": float(np.mean(rotations)),
            "relative_rotation_std_deg": float(np.std(rotations, ddof=0)),
            "max_marker_rotation_deviation_deg": float(
                max(row["rotation_deviation_deg"] for row in per_marker)
            ),
            "max_marker_translation_deviation_mm": float(
                max(row["translation_deviation_mm"] for row in per_marker)
            ),
            "marker_edge_count": int(len(edge_array)),
            "marker_edge_mean_mm": float(edge_array.mean()),
            "marker_edge_min_mm": float(edge_array.min()),
            "marker_edge_max_mm": float(edge_array.max()),
            "marker_edge_max_abs_error_mm": float(np.max(np.abs(edge_array - TIP3D_MARKER_SIZE_MM))),
            "max_center_distance_std_mm": float(
                max(value["std_mm"] for value in pair_summary.values())
            ),
            "marker_center_distances": pair_summary,
        },
    }

