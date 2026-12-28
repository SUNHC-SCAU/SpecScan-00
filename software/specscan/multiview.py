"""Marker-board registration, object extraction and multi-view merging."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

from .geometry import rigid_transform
from .stereo import PointCloud, voxel_downsample


@dataclass
class MergeResult:
    cloud: PointCloud
    view_counts: list[int]
    used_views: int


def transform_points(
    points: np.ndarray, R: np.ndarray, t: np.ndarray
) -> np.ndarray:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    return (pts @ np.asarray(R, dtype=np.float64).T) + np.asarray(t, dtype=np.float64).reshape(1, 3)


def cloud_to_board_frame(
    cloud: PointCloud,
    R_board_to_camera: np.ndarray,
    t_board_to_camera: np.ndarray,
) -> PointCloud:
    """Transform a cloud from the left-camera frame to the marker-board frame."""

    R = np.asarray(R_board_to_camera, dtype=np.float64)
    t = np.asarray(t_board_to_camera, dtype=np.float64).reshape(3)
    pts = np.asarray(cloud.points, dtype=np.float64).reshape(-1, 3)
    board_pts = (pts - t) @ R
    return PointCloud(points=board_pts, colors=cloud.colors, frame="board")


def extract_object_points(
    cloud: PointCloud,
    R_board_to_camera: np.ndarray,
    t_board_to_camera: np.ndarray,
    z_min_mm: float = -160.0,
    z_max_mm: float = -2.0,
    radius_mm: float = 25.0,
    center_xy_mm: tuple[float, float] = (0.0, 0.0),
) -> PointCloud:
    """Keep points in front of the marker board and inside the turntable region."""

    board_cloud = cloud_to_board_frame(cloud, R_board_to_camera, t_board_to_camera)
    pts = np.asarray(board_cloud.points, dtype=np.float64).reshape(-1, 3)
    keep = (pts[:, 2] >= float(z_min_mm)) & (pts[:, 2] <= float(z_max_mm))
    keep &= (pts[:, 0] - center_xy_mm[0]) ** 2 + (pts[:, 1] - center_xy_mm[1]) ** 2 <= float(radius_mm) ** 2
    colors = board_cloud.colors[keep] if board_cloud.colors is not None else None
    return PointCloud(points=pts[keep], colors=colors, frame="board")


def statistical_outlier_filter(
    points: np.ndarray,
    colors: np.ndarray | None = None,
    k: int = 12,
    std_ratio: float = 2.5,
) -> tuple[np.ndarray, np.ndarray | None]:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if len(pts) <= k:
        return pts, colors
    tree = cKDTree(pts)
    distances, _ = tree.query(pts, k=k)
    mean_distance = distances[:, 1:].mean(axis=1)
    threshold = mean_distance.mean() + std_ratio * mean_distance.std()
    keep = mean_distance <= threshold
    return pts[keep], (colors[keep] if colors is not None else None)


def merge_point_clouds(
    clouds: list[PointCloud],
    board_poses: list[tuple[np.ndarray, np.ndarray]],
    *,
    board_radius_mm: float = 25.0,
    z_min_mm: float = -160.0,
    z_max_mm: float = -2.0,
    voxel_mm: float = 0.8,
    outlier_k: int = 12,
    outlier_std_ratio: float = 2.5,
) -> MergeResult:
    if len(clouds) != len(board_poses):
        raise ValueError("Cloud and board-pose counts differ")
    all_points = []
    all_colors = []
    counts = []
    for cloud, (R_board, t_board) in zip(clouds, board_poses):
        object_cloud = extract_object_points(
            cloud,
            R_board,
            t_board,
            z_min_mm=z_min_mm,
            z_max_mm=z_max_mm,
            radius_mm=board_radius_mm,
        )
        counts.append(len(object_cloud))
        if len(object_cloud):
            all_points.append(np.asarray(object_cloud.points, dtype=np.float64))
            if object_cloud.colors is not None:
                all_colors.append(np.asarray(object_cloud.colors, dtype=np.uint8))
    if not all_points:
        raise RuntimeError("No object points survived board/region filtering")
    points = np.vstack(all_points)
    colors = np.vstack(all_colors) if len(all_colors) == len(all_points) else None
    points, colors = voxel_downsample(points, colors, voxel_mm=voxel_mm)
    points, colors = statistical_outlier_filter(points, colors, k=outlier_k, std_ratio=outlier_std_ratio)
    return MergeResult(
        cloud=PointCloud(points=points, colors=colors, frame="board"),
        view_counts=counts,
        used_views=sum(1 for count in counts if count > 0),
    )


def icp_point_to_point(
    source: np.ndarray,
    target: np.ndarray,
    max_iterations: int = 30,
    tolerance_mm: float = 1e-4,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Rigid point-to-point ICP; returns R, t and final RMS nearest-neighbour error."""

    src = np.asarray(source, dtype=np.float64).reshape(-1, 3)
    dst = np.asarray(target, dtype=np.float64).reshape(-1, 3)
    if len(src) < 3 or len(dst) < 3:
        raise ValueError("ICP needs at least three points per cloud")
    tree = cKDTree(dst)
    R_total = np.eye(3, dtype=np.float64)
    t_total = np.zeros(3, dtype=np.float64)
    current = src.copy()
    error = float("inf")
    for _ in range(int(max_iterations)):
        distances, indices = tree.query(current, k=1)
        matched = dst[indices]
        R, t = rigid_transform(current, matched)
        current = (current @ R.T) + t
        R_total = R @ R_total
        t_total = R @ t_total + t
        error = float(np.sqrt(np.mean(np.sum((current - matched) ** 2, axis=1))))
        if error < tolerance_mm:
            break
    return R_total, t_total, error


def align_clouds_icp(
    source: PointCloud,
    target: PointCloud,
    max_iterations: int = 30,
) -> tuple[PointCloud, np.ndarray, np.ndarray, float]:
    R, t, error = icp_point_to_point(
        np.asarray(source.points), np.asarray(target.points), max_iterations=max_iterations
    )
    points = (np.asarray(source.points, dtype=np.float64) @ R.T) + t
    return PointCloud(points=points, colors=source.colors, frame=target.frame), R, t, error
