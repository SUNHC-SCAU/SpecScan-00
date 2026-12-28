"""Process a multi-view turntable capture session."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from .config import MarkerBoard, StereoRig, default_board
from .markers import detect_markers, marker_mask, solve_board_pose
from .measure import measure_cloud
from .multiview import merge_point_clouds
from .report import write_json
from .stereo import point_cloud_from_stereo


@dataclass
class SessionView:
    index: int
    directory: Path
    left_path: Path
    right_path: Path


def discover_views(session_dir: str | Path) -> list[SessionView]:
    session_dir = Path(session_dir)
    views: list[SessionView] = []
    for child in sorted(session_dir.iterdir()):
        if not child.is_dir() or not child.name.startswith("view_"):
            continue
        left = child / "left.png"
        right = child / "right.png"
        if left.exists() and right.exists():
            try:
                index = int(child.name.split("_", 1)[1])
            except ValueError:
                index = len(views)
            views.append(SessionView(index=index, directory=child, left_path=left, right_path=right))
    return views


def foreground_mask(
    image: np.ndarray,
    background: np.ndarray,
    threshold: int = 15,
    dilate_px: int = 3,
) -> np.ndarray:
    """Difference mask between the sample image and an empty-turntable image."""

    diff = cv2.absdiff(image, background)
    gray = cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, int(threshold), 255, cv2.THRESH_BINARY)
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    if dilate_px > 0:
        mask = cv2.dilate(
            mask, np.ones((2 * int(dilate_px) + 1, 2 * int(dilate_px) + 1), np.uint8)
        )
    return mask


def process_session(
    rig: StereoRig,
    session_dir: str | Path,
    out_dir: str | Path,
    *,
    board: MarkerBoard | None = None,
    num_disparities: int = 320,
    block_size: int = 5,
    voxel_mm: float = 1.0,
    max_board_reproj_px: float = 5.0,
) -> dict:
    board = board or default_board()
    session_dir = Path(session_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    views = discover_views(session_dir)
    if not views:
        raise RuntimeError(f"No view_XXX folders with left.png/right.png under {session_dir}")

    clouds = []
    board_poses = []
    records = []
    for view in views:
        left = cv2.imread(str(view.left_path))
        right = cv2.imread(str(view.right_path))
        if left is None or right is None:
            records.append({"view": view.index, "error": "unreadable image"})
            continue
        try:
            cloud, _, _ = point_cloud_from_stereo(
                rig, left, right, num_disparities=num_disparities, block_size=block_size
            )
            detections = detect_markers(left, board.dictionary_name, board.marker_ids)
            if not detections:
                records.append({"view": view.index, "error": "no board markers"})
                continue
            marker_region = marker_mask(left.shape[:2], detections)
            background_left = view.directory / "background_left.png"
            background_right = view.directory / "background_right.png"
            used_background = False
            if background_left.exists() and background_right.exists():
                bg_left = cv2.imread(str(background_left))
                bg_right = cv2.imread(str(background_right))
                if bg_left is not None and bg_right is not None:
                    foreground = foreground_mask(left, bg_left)
                    fraction = float((foreground > 0).mean())
                    if 0.001 < fraction < 0.8:
                        remove_mask = cv2.bitwise_or(cv2.bitwise_not(foreground), marker_region)
                        cloud = _remove_points_in_mask(cloud, rig.left, remove_mask)
                        used_background = True
            if not used_background:
                cloud = _remove_points_in_mask(cloud, rig.left, marker_region)
            R_board, t_board, error, used_ids = solve_board_pose(
                detections, board, rig.left, max_reproj_px=max_board_reproj_px
            )
            clouds.append(cloud)
            board_poses.append((R_board, t_board))
            records.append(
                {
                    "view": view.index,
                    "stereo_points": len(cloud),
                    "board_markers": used_ids,
                    "board_reprojection_px": float(error),
                    "background_mask_used": used_background,
                    "board_pose_R": np.asarray(R_board, dtype=np.float64).tolist(),
                    "board_pose_t_mm": np.asarray(t_board, dtype=np.float64).reshape(3).tolist(),
                }
            )
        except Exception as exc:
            records.append({"view": view.index, "error": str(exc)})

    if not clouds:
        raise RuntimeError("No usable views; check images, calibration and marker visibility")
    merged = merge_point_clouds(clouds, board_poses, voxel_mm=voxel_mm)
    merged.cloud.save_ply(str(out_dir / "object_cloud.ply"))
    measurement = measure_cloud(merged.cloud.points)
    summary = {
        "session_dir": str(session_dir),
        "baseline_mm": rig.baseline_mm,
        "views_total": len(views),
        "views_used": merged.used_views,
        "per_view": records,
        "view_point_counts": merged.view_counts,
        "object_points": len(merged.cloud),
        "measurement": measurement,
        "note": "Design-stage merged point cloud.",
    }
    write_json(out_dir / "session_summary.json", summary)
    return summary


def _remove_points_in_mask(cloud, camera, mask):
    from .stereo import PointCloud

    points = np.asarray(cloud.points, dtype=np.float64)
    if not len(points):
        return cloud
    finite = np.isfinite(points).all(axis=1) & (points[:, 2] > 1e-6)
    keep = np.zeros(len(points), dtype=bool)
    keep[finite] = True
    uv = camera.project(points[finite])
    xi = np.round(uv[:, 0]).astype(int)
    yi = np.round(uv[:, 1]).astype(int)
    in_image = (xi >= 0) & (xi < camera.width) & (yi >= 0) & (yi < camera.height)
    inside = np.zeros(len(xi), dtype=bool)
    inside[in_image] = mask[yi[in_image], xi[in_image]] > 0
    indices = np.flatnonzero(finite)
    keep[indices[inside]] = False
    colors = cloud.colors[keep] if cloud.colors is not None else None
    return PointCloud(points=points[keep], colors=colors, frame=cloud.frame)
