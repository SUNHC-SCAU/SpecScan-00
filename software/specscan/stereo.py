"""Rectification, SGBM disparity and point-cloud extraction."""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from .config import StereoRig


@dataclass
class Rectification:
    left: np.ndarray
    right: np.ndarray
    R1: np.ndarray
    R2: np.ndarray
    P1: np.ndarray
    P2: np.ndarray
    Q: np.ndarray
    roi_left: tuple[int, int, int, int]
    roi_right: tuple[int, int, int, int]


@dataclass
class PointCloud:
    points: np.ndarray
    colors: np.ndarray | None = None
    frame: str = "left"

    def __len__(self) -> int:
        return int(len(self.points))

    def bounds(self) -> tuple[np.ndarray, np.ndarray]:
        pts = np.asarray(self.points, dtype=np.float64).reshape(-1, 3)
        if not len(pts):
            raise ValueError("Empty point cloud")
        return pts.min(axis=0), pts.max(axis=0)

    def save_ply(self, path: str) -> None:
        pts = np.asarray(self.points, dtype=np.float64).reshape(-1, 3)
        colors = (
            np.asarray(self.colors, dtype=np.uint8).reshape(-1, 3)
            if self.colors is not None
            else np.full((len(pts), 3), 180, dtype=np.uint8)
        )
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("ply\nformat ascii 1.0\n")
            handle.write(f"element vertex {len(pts)}\n")
            handle.write("property float x\nproperty float y\nproperty float z\n")
            handle.write("property uchar red\nproperty uchar green\nproperty uchar blue\n")
            handle.write("end_header\n")
            for (x, y, z), (b, g, r) in zip(pts, colors):
                handle.write(f"{x:.4f} {y:.4f} {z:.4f} {int(r)} {int(g)} {int(b)}\n")


def rectify(rig: StereoRig, left_image: np.ndarray, right_image: np.ndarray) -> Rectification:
    image_size = (int(rig.left.width), int(rig.left.height))
    R1, R2, P1, P2, Q, roi_left, roi_right = cv2.stereoRectify(
        rig.left.K,
        rig.left.dist,
        rig.right.K,
        rig.right.dist,
        image_size,
        rig.R,
        np.asarray(rig.T, dtype=np.float64).reshape(3, 1),
        flags=cv2.CALIB_ZERO_DISPARITY,
        alpha=0.0,
        newImageSize=image_size,
    )
    map1x, map1y = cv2.initUndistortRectifyMap(
        rig.left.K, rig.left.dist, R1, P1, image_size, cv2.CV_32FC1
    )
    map2x, map2y = cv2.initUndistortRectifyMap(
        rig.right.K, rig.right.dist, R2, P2, image_size, cv2.CV_32FC1
    )
    left_rect = cv2.remap(left_image, map1x, map1y, cv2.INTER_LINEAR)
    right_rect = cv2.remap(right_image, map2x, map2y, cv2.INTER_LINEAR)
    return Rectification(
        left=left_rect,
        right=right_rect,
        R1=R1,
        R2=R2,
        P1=P1,
        P2=P2,
        Q=Q,
        roi_left=tuple(int(v) for v in roi_left),
        roi_right=tuple(int(v) for v in roi_right),
    )


def disparity_sgbm(
    left_rect: np.ndarray,
    right_rect: np.ndarray,
    num_disparities: int = 320,
    block_size: int = 5,
    min_disparity: int = 0,
    uniqueness_ratio: int = 10,
    speckle_window_size: int = 80,
    speckle_range: int = 2,
) -> np.ndarray:
    if num_disparities % 16 != 0:
        raise ValueError("num_disparities must be a multiple of 16")
    left_gray = cv2.cvtColor(left_rect, cv2.COLOR_BGR2GRAY)
    right_gray = cv2.cvtColor(right_rect, cv2.COLOR_BGR2GRAY)
    channels = 1
    p1 = 8 * channels * block_size * block_size
    p2 = 32 * channels * block_size * block_size
    matcher = cv2.StereoSGBM_create(
        minDisparity=min_disparity,
        numDisparities=num_disparities,
        blockSize=block_size,
        P1=p1,
        P2=p2,
        disp12MaxDiff=1,
        uniquenessRatio=uniqueness_ratio,
        speckleWindowSize=speckle_window_size,
        speckleRange=speckle_range,
        mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
    )
    disparity = matcher.compute(left_gray, right_gray).astype(np.float32) / 16.0
    disparity[disparity <= 0.0] = np.nan
    return disparity


def points_from_disparity(
    disparity: np.ndarray,
    Q: np.ndarray,
    colors: np.ndarray | None = None,
    min_disparity: float = 1.0,
    max_disparity: float | None = None,
    mask: np.ndarray | None = None,
) -> PointCloud:
    disp = np.asarray(disparity, dtype=np.float32).copy()
    finite = np.isfinite(disp) & (disp > min_disparity)
    if max_disparity is not None:
        finite &= disp < float(max_disparity)
    if mask is not None:
        finite &= mask.astype(bool)
    disp[~finite] = 0.0
    points = cv2.reprojectImageTo3D(disp, Q)
    valid = finite & np.isfinite(points).all(axis=2)
    output_colors = None
    if colors is not None:
        output_colors = colors[valid]
    return PointCloud(points=points[valid], colors=output_colors, frame="rectified-left")


def point_cloud_from_stereo(
    rig: StereoRig,
    left_image: np.ndarray,
    right_image: np.ndarray,
    mask: np.ndarray | None = None,
    num_disparities: int = 320,
    block_size: int = 5,
) -> tuple[PointCloud, Rectification, np.ndarray]:
    rect = rectify(rig, left_image, right_image)
    disparity = disparity_sgbm(
        rect.left, rect.right, num_disparities=num_disparities, block_size=block_size
    )
    cloud = points_from_disparity(disparity, rect.Q, colors=rect.left, mask=mask)
    # Q returns points in the rectified left-camera frame.  Rotate back to the
    # original left-camera frame so marker-board poses can be used directly.
    cloud.points = (np.asarray(cloud.points, dtype=np.float64) @ rect.R1)
    cloud.frame = "left"
    return cloud, rect, disparity


def voxel_downsample(
    points: np.ndarray,
    colors: np.ndarray | None = None,
    voxel_mm: float = 1.0,
) -> tuple[np.ndarray, np.ndarray | None]:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if not len(pts):
        return pts, colors
    keys = np.floor(pts / float(voxel_mm)).astype(np.int64)
    _, inverse, counts = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    sums = np.zeros((len(counts), 3), dtype=np.float64)
    np.add.at(sums, inverse, pts)
    out_points = sums / counts[:, None]
    out_colors = None
    if colors is not None:
        cols = np.asarray(colors, dtype=np.float64).reshape(-1, 3)
        col_sums = np.zeros((len(counts), 3), dtype=np.float64)
        np.add.at(col_sums, inverse, cols)
        out_colors = np.clip(col_sums / counts[:, None], 0, 255).astype(np.uint8)
    return out_points, out_colors


def crop_cloud(
    cloud: PointCloud,
    x_range: tuple[float, float] | None = None,
    y_range: tuple[float, float] | None = None,
    z_range: tuple[float, float] | None = None,
) -> PointCloud:
    pts = np.asarray(cloud.points, dtype=np.float64).reshape(-1, 3)
    keep = np.ones(len(pts), dtype=bool)
    for values, limits in ((pts[:, 0], x_range), (pts[:, 1], y_range), (pts[:, 2], z_range)):
        if limits is not None:
            keep &= (values >= limits[0]) & (values <= limits[1])
    colors = cloud.colors[keep] if cloud.colors is not None else None
    return PointCloud(points=pts[keep], colors=colors, frame=cloud.frame)
