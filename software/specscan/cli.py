"""Command-line entry points for calibration, scanning and validation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

from .calibration import calibrate_intrinsics, calibrate_stereo_from_images
from .config import CameraModel, StereoRig, default_board
from .markers import detect_markers, draw_detections, solve_board_pose
from .measure import measure_cloud
from .multiview import extract_object_points
from .report import write_json
from .session import process_session
from .stereo import point_cloud_from_stereo
from .validation import (
    run_synthetic_benchmarks,
    run_tip3d_validation,
    write_validation_outputs,
)


def _read_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _read_images(directory: str | Path) -> list[np.ndarray]:
    directory = Path(directory)
    files = sorted(
        path
        for path in directory.iterdir()
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}
    )
    images = [cv2.imread(str(path)) for path in files]
    images = [image for image in images if image is not None]
    if not images:
        raise SystemExit(f"No readable images in {directory}")
    return images


def _camera_from_calibration(data: dict) -> CameraModel:
    image_size = data.get("image_size")
    width = int(data.get("width", image_size[0] if image_size else 0))
    height = int(data.get("height", image_size[1] if image_size else 0))
    if width <= 0 or height <= 0:
        raise SystemExit("Calibration file is missing width/height")
    return CameraModel(
        K=np.asarray(data["K"], dtype=np.float64),
        dist=np.asarray(data["dist"], dtype=np.float64).reshape(-1),
        width=width,
        height=height,
    )


def cmd_calibrate(args) -> None:
    images = _read_images(args.images)
    squares_x, squares_y = args.pattern
    result = calibrate_intrinsics(
        images,
        pattern_size=(squares_x - 1, squares_y - 1),
        square_mm=args.square_mm,
    )
    write_json(
        args.out,
        {
            "used_views": result["used_views"],
            "rms_reprojection_px": result["rms_reprojection_px"],
            "K": result["K"],
            "dist": result["dist"],
            "width": result["width"],
            "height": result["height"],
            "pattern_size_inner": list(result["pattern_size"]),
            "square_mm": result["square_mm"],
        },
    )
    print(
        f"calibrated {result['used_views']} views; rms={result['rms_reprojection_px']:.4f} px; "
        f"wrote {args.out}"
    )


def cmd_stereo_calibrate(args) -> None:
    left_images = _read_images(args.left_images)
    right_images = _read_images(args.right_images)
    left_data = _read_json(args.left_calib)
    right_data = _read_json(args.right_calib)
    left_camera = _camera_from_calibration(left_data)
    right_camera = _camera_from_calibration(right_data)
    result = calibrate_stereo_from_images(
        left_images,
        right_images,
        left_camera.K,
        left_camera.dist,
        right_camera.K,
        right_camera.dist,
        pattern_size=tuple(left_data.get("pattern_size_inner", (8, 5))),
        square_mm=float(left_data.get("square_mm", args.square_mm)),
    )
    rig = StereoRig(
        left=left_camera,
        right=right_camera,
        R=np.asarray(result["R"], dtype=np.float64),
        T=np.asarray(result["T"], dtype=np.float64).reshape(3),
    )
    write_json(
        args.out,
        {
            "used_views": result["used_views"],
            "rms_reprojection_px": result["rms_reprojection_px"],
            **rig.to_dict(),
        },
    )
    print(
        f"stereo calibrated {result['used_views']} views; rms={result['rms_reprojection_px']:.4f} px; "
        f"baseline={rig.baseline_mm:.3f} mm; wrote {args.out}"
    )


def cmd_scan(args) -> None:
    left_image = cv2.imread(args.left)
    right_image = cv2.imread(args.right)
    if left_image is None or right_image is None:
        raise SystemExit("Could not read left/right images")
    rig_data = _read_json(args.rig)
    rig = StereoRig.from_dict(rig_data)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cloud, rect, disparity = point_cloud_from_stereo(
        rig,
        left_image,
        right_image,
        num_disparities=args.num_disparities,
        block_size=args.block_size,
    )
    cloud.save_ply(str(out_dir / "cloud.ply"))
    summary = {
        "left_image": str(args.left),
        "right_image": str(args.right),
        "baseline_mm": rig.baseline_mm,
        "n_points": len(cloud),
        "num_disparities": args.num_disparities,
        "note": "Design-stage scan output.",
    }
    if not args.no_board:
        board = default_board()
        left_detections = detect_markers(
            left_image, board.dictionary_name, board.marker_ids
        )
        cv2.imwrite(str(out_dir / "markers.png"), draw_detections(left_image, left_detections))
        if left_detections:
            try:
                R_board, t_board, error, used_ids = solve_board_pose(
                    left_detections, board, rig.left
                )
                object_cloud = extract_object_points(cloud, R_board, t_board)
                if len(object_cloud):
                    object_cloud.save_ply(str(out_dir / "object_cloud.ply"))
                    summary["object"] = {
                        "n_points": len(object_cloud),
                        "measurement": measure_cloud(object_cloud.points),
                        "board_pose_reprojection_px": error,
                        "board_marker_ids": used_ids,
                    }
                else:
                    summary["object"] = {"n_points": 0, "note": "No points in board-defined object region"}
            except Exception as exc:
                summary["object"] = {"error": str(exc)}
        else:
            summary["object"] = {"note": "No board markers detected; object segmentation skipped"}
    write_json(out_dir / "scan_summary.json", summary)
    print(f"wrote {out_dir / 'cloud.ply'}; points={len(cloud)}")
    if "object" in summary and "measurement" in summary["object"]:
        dims = summary["object"]["measurement"].get("oriented_bounding_box", {}).get("dimensions_sorted_mm")
        print(f"object points={summary['object']['n_points']}; dimensions_sorted_mm={dims}")


def cmd_validate(args) -> None:
    synthetic = None
    real = None
    if not args.skip_synthetic:
        synthetic = run_synthetic_benchmarks(args.synthetic_views, args.stereo_views)
    if not args.skip_real:
        data_dir = Path(args.data_dir)
        if data_dir.exists():
            real = run_tip3d_validation(data_dir)
        else:
            print(f"TIP3D data directory not found: {data_dir}; skipping real-data validation")
    write_validation_outputs(args.out_dir, args.data_dir, synthetic=synthetic, real=real)
    print(f"wrote {Path(args.out_dir) / 'validation.json'}")
    print(f"wrote {Path(args.out_dir) / 'validation.html'}")
    if synthetic:
        print(
            "synthetic intrinsic RMS:",
            round(synthetic["intrinsic_calibration"]["rms_reprojection_px"], 4),
            "px; stereo translation error:",
            round(synthetic["stereo_calibration"]["translation_error_mm"], 3),
            "mm",
        )
    if real:
        summary = real.get("summary", {})
        print(
            "TIP3D baseline:",
            round(summary.get("baseline_mean_mm", float("nan")), 2),
            "mm; marker edge mean:",
            round(summary.get("marker_edge_mean_mm", float("nan")), 3),
            "mm; max centre-distance std:",
            round(summary.get("max_center_distance_std_mm", float("nan")), 4),
            "mm",
        )


def cmd_scan_session(args) -> None:
    rig = StereoRig.from_dict(_read_json(args.rig))
    summary = process_session(
        rig,
        args.session,
        args.out_dir,
        num_disparities=args.num_disparities,
        block_size=args.block_size,
        voxel_mm=args.voxel_mm,
    )
    print(
        f"wrote {Path(args.out_dir) / 'object_cloud.ply'}; "
        f"views {summary['views_used']}/{summary['views_total']}; "
        f"object points {summary['object_points']}"
    )
    dims = summary["measurement"].get("oriented_bounding_box", {}).get("dimensions_sorted_mm")
    if dims:
        print(f"dimensions_sorted_mm={dims}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="specscan", description="SpecScan small-part 3D scanning tools")
    sub = parser.add_subparsers(dest="command", required=True)

    calibrate = sub.add_parser("calibrate", help="Calibrate one camera from checkerboard images")
    calibrate.add_argument("--images", required=True)
    calibrate.add_argument("--pattern", nargs=2, type=int, default=[9, 6], metavar=("COLS", "ROWS"))
    calibrate.add_argument("--square-mm", type=float, default=30.0)
    calibrate.add_argument("--out", required=True)
    calibrate.set_defaults(func=cmd_calibrate)

    stereo = sub.add_parser("stereo-calibrate", help="Calibrate stereo extrinsics from paired images")
    stereo.add_argument("--left-images", required=True)
    stereo.add_argument("--right-images", required=True)
    stereo.add_argument("--left-calib", required=True)
    stereo.add_argument("--right-calib", required=True)
    stereo.add_argument("--square-mm", type=float, default=30.0)
    stereo.add_argument("--out", required=True)
    stereo.set_defaults(func=cmd_stereo_calibrate)

    scan = sub.add_parser("scan", help="Process a stereo pair into a point cloud and object measurement")
    scan.add_argument("--left", required=True)
    scan.add_argument("--right", required=True)
    scan.add_argument("--rig", required=True)
    scan.add_argument("--out-dir", default="results/scan")
    scan.add_argument("--num-disparities", type=int, default=320)
    scan.add_argument("--block-size", type=int, default=5)
    scan.add_argument("--no-board", action="store_true")
    scan.set_defaults(func=cmd_scan)

    session = sub.add_parser("scan-session", help="Merge a multi-view turntable session")
    session.add_argument("--session", required=True)
    session.add_argument("--rig", required=True)
    session.add_argument("--out-dir", default="results/session")
    session.add_argument("--num-disparities", type=int, default=320)
    session.add_argument("--block-size", type=int, default=5)
    session.add_argument("--voxel-mm", type=float, default=1.0)
    session.set_defaults(func=cmd_scan_session)

    validate = sub.add_parser("validate", help="Run synthetic and real-data validation")
    validate.add_argument("--data-dir", default="data/tip3d/G-TS-O-HI-7")
    validate.add_argument("--out-dir", default="results")
    validate.add_argument("--synthetic-views", type=int, default=30)
    validate.add_argument("--stereo-views", type=int, default=20)
    validate.add_argument("--skip-real", action="store_true")
    validate.add_argument("--skip-synthetic", action="store_true")
    validate.set_defaults(func=cmd_validate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except (RuntimeError, ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0
