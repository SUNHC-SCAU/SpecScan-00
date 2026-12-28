"""Checkerboard intrinsic and stereo calibration."""

from __future__ import annotations

import cv2
import numpy as np

from .config import CameraModel, StereoRig, default_camera, default_rig
from .geometry import project_points, rotation_matrix


def checkerboard_texture(
    squares_x: int = 9,
    squares_y: int = 6,
    square_px: int = 90,
    border_squares: int = 1,
) -> np.ndarray:
    """Return a grayscale checkerboard with a white quiet border."""

    total_x = squares_x + 2 * border_squares
    total_y = squares_y + 2 * border_squares
    texture = np.full((total_y * square_px, total_x * square_px), 255, dtype=np.uint8)
    for j in range(squares_y):
        for i in range(squares_x):
            if (i + j) % 2 == 0:
                x0 = (i + border_squares) * square_px
                y0 = (j + border_squares) * square_px
                texture[y0 : y0 + square_px, x0 : x0 + square_px] = 0
    return texture


def render_checkerboard_view(
    camera: CameraModel,
    texture: np.ndarray,
    R_board: np.ndarray,
    t_board: np.ndarray,
    squares_x: int = 9,
    squares_y: int = 6,
    border_squares: int = 1,
    square_mm: float = 30.0,
    seed: int = 0,
) -> np.ndarray:
    width, height = camera.width, camera.height
    total_x = squares_x + 2 * border_squares
    total_y = squares_y + 2 * border_squares
    half_w = total_x * square_mm / 2.0
    half_h = total_y * square_mm / 2.0
    corners_local = np.array(
        [[-half_w, -half_h, 0.0], [half_w, -half_h, 0.0], [half_w, half_h, 0.0], [-half_w, half_h, 0.0]],
        dtype=np.float64,
    )
    corners_world = (corners_local @ np.asarray(R_board, dtype=np.float64).T) + np.asarray(
        t_board, dtype=np.float64
    ).reshape(1, 3)
    corners_px = project_points(corners_world, camera.K, np.eye(3), np.zeros(3))
    h, w = texture.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    H = cv2.getPerspectiveTransform(src, np.float32(corners_px))
    warped = cv2.warpPerspective(texture, H, (width, height), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(
        np.full((h, w), 255, dtype=np.uint8), H, (width, height), flags=cv2.INTER_NEAREST
    )
    image = np.full((height, width), 32, dtype=np.uint8)
    image[mask > 0] = warped[mask > 0]
    if seed:
        rng = np.random.default_rng(seed)
        image = np.clip(image.astype(np.float32) + rng.normal(0.0, 1.5, image.shape), 0, 255).astype(np.uint8)
    return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)


def render_checkerboard_pair(
    rig: StereoRig,
    texture: np.ndarray,
    R_board_left: np.ndarray,
    t_board_left: np.ndarray,
    **kwargs,
) -> tuple[np.ndarray, np.ndarray]:
    R = np.asarray(rig.R, dtype=np.float64)
    T = np.asarray(rig.T, dtype=np.float64).reshape(3)
    R_board_right = R @ np.asarray(R_board_left, dtype=np.float64)
    t_board_right = R @ np.asarray(t_board_left, dtype=np.float64).reshape(3) + T
    left = render_checkerboard_view(rig.left, texture, R_board_left, t_board_left, **kwargs)
    right = render_checkerboard_view(rig.right, texture, R_board_right, t_board_right, **kwargs)
    return left, right


def _detect_checkerboard(
    images: list[np.ndarray], pattern_size: tuple[int, int]
) -> tuple[list[np.ndarray], list[np.ndarray], int]:
    objp = np.zeros((pattern_size[0] * pattern_size[1], 3), np.float64)
    objp[:, :2] = np.mgrid[0 : pattern_size[0], 0 : pattern_size[1]].T.reshape(-1, 2)
    objpoints: list[np.ndarray] = []
    imgpoints: list[np.ndarray] = []
    used = 0
    for img in images:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
        ok, corners = cv2.findChessboardCorners(
            gray,
            pattern_size,
            None,
            flags=cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE,
        )
        if not ok:
            continue
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
        corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), criteria)
        objpoints.append(objp.copy())
        imgpoints.append(corners.reshape(-1, 2))
        used += 1
    return objpoints, imgpoints, used


def calibrate_intrinsics(
    images: list[np.ndarray],
    pattern_size: tuple[int, int] = (8, 5),
    square_mm: float = 30.0,
    image_size: tuple[int, int] | None = None,
) -> dict:
    objpoints, imgpoints, used = _detect_checkerboard(images, pattern_size)
    if used < 3:
        raise RuntimeError(f"Only {used} checkerboard views detected; need at least 3")
    objpoints = [points * square_mm for points in objpoints]
    if image_size is None:
        image_size = (images[0].shape[1], images[0].shape[0])
    rms, K, dist, _, _ = cv2.calibrateCamera(objpoints, imgpoints, image_size, None, None)
    return {
        "used_views": used,
        "rms_reprojection_px": float(rms),
        "K": K,
        "dist": dist.reshape(-1),
        "width": int(image_size[0]),
        "height": int(image_size[1]),
        "image_size": image_size,
        "pattern_size": pattern_size,
        "square_mm": square_mm,
    }


def calibrate_stereo_from_images(
    left_images: list[np.ndarray],
    right_images: list[np.ndarray],
    K_left: np.ndarray,
    dist_left: np.ndarray,
    K_right: np.ndarray,
    dist_right: np.ndarray,
    pattern_size: tuple[int, int] = (8, 5),
    square_mm: float = 30.0,
    image_size: tuple[int, int] | None = None,
) -> dict:
    if len(left_images) != len(right_images):
        raise ValueError("Left/right image counts differ")
    objp = np.zeros((pattern_size[0] * pattern_size[1], 3), np.float64)
    objp[:, :2] = np.mgrid[0 : pattern_size[0], 0 : pattern_size[1]].T.reshape(-1, 2)
    objp = objp * square_mm
    objpoints: list[np.ndarray] = []
    left_points: list[np.ndarray] = []
    right_points: list[np.ndarray] = []
    for left, right in zip(left_images, right_images):
        gl = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY) if left.ndim == 3 else left
        gr = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY) if right.ndim == 3 else right
        ok_l, cl = cv2.findChessboardCorners(gl, pattern_size, None)
        ok_r, cr = cv2.findChessboardCorners(gr, pattern_size, None)
        if not (ok_l and ok_r):
            continue
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
        cl = cv2.cornerSubPix(gl, cl, (11, 11), (-1, -1), criteria)
        cr = cv2.cornerSubPix(gr, cr, (11, 11), (-1, -1), criteria)
        objpoints.append(objp.copy())
        left_points.append(cl.reshape(-1, 2))
        right_points.append(cr.reshape(-1, 2))
    if len(objpoints) < 3:
        raise RuntimeError(f"Only {len(objpoints)} stereo views detected; need at least 3")
    if image_size is None:
        image_size = (left_images[0].shape[1], left_images[0].shape[0])
    flags = cv2.CALIB_FIX_INTRINSIC
    rms, K_l, d_l, K_r, d_r, R, T, E, F = cv2.stereoCalibrate(
        objpoints,
        left_points,
        right_points,
        np.asarray(K_left, dtype=np.float64),
        np.asarray(dist_left, dtype=np.float64),
        np.asarray(K_right, dtype=np.float64),
        np.asarray(dist_right, dtype=np.float64),
        image_size,
        flags=flags,
        criteria=(cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 80, 1e-6),
    )
    return {
        "used_views": len(objpoints),
        "rms_reprojection_px": float(rms),
        "R": R,
        "T": T.reshape(-1),
        "K_left": K_l,
        "dist_left": d_l.reshape(-1),
        "K_right": K_r,
        "dist_right": d_r.reshape(-1),
        "image_size": image_size,
    }


def synthetic_calibration_benchmark(
    n_views: int = 30,
    seed: int = 20261228,
    camera: CameraModel | None = None,
) -> dict:
    camera = camera or default_camera()
    texture = checkerboard_texture()
    rng = np.random.default_rng(seed)
    images: list[np.ndarray] = []
    for i in range(n_views):
        if i == 0:
            R_board = np.eye(3)
            t_board = np.array([0.0, 0.0, 800.0])
        else:
            R_board = rotation_matrix(*rng.uniform(-22, 22, size=3))
            t_board = np.array(
                [
                    rng.uniform(-90.0, 90.0),
                    rng.uniform(-60.0, 60.0),
                    800.0 + rng.uniform(-50.0, 50.0),
                ]
            )
        images.append(render_checkerboard_view(camera, texture, R_board, t_board, seed=seed + i))
    result = calibrate_intrinsics(images)
    K_gt = np.asarray(camera.K, dtype=np.float64)
    K = result["K"]
    return {
        "camera": camera.to_dict(),
        "n_views_requested": n_views,
        "used_views": result["used_views"],
        "rms_reprojection_px": result["rms_reprojection_px"],
        "K": K.tolist(),
        "dist": result["dist"].tolist(),
        "fx_rel_error_pct": float(abs(K[0, 0] - K_gt[0, 0]) / K_gt[0, 0] * 100),
        "fy_rel_error_pct": float(abs(K[1, 1] - K_gt[1, 1]) / K_gt[1, 1] * 100),
        "cx_error_px": float(K[0, 2] - K_gt[0, 2]),
        "cy_error_px": float(K[1, 2] - K_gt[1, 2]),
    }


def synthetic_stereo_benchmark(
    n_views: int = 20,
    seed: int = 20261228,
    rig: StereoRig | None = None,
) -> dict:
    rig = rig or default_rig()
    texture = checkerboard_texture()
    rng = np.random.default_rng(seed)
    left_images: list[np.ndarray] = []
    right_images: list[np.ndarray] = []
    for i in range(n_views):
        if i == 0:
            R_board = np.eye(3)
            t_board = np.array([0.0, 0.0, 800.0])
        else:
            R_board = rotation_matrix(*rng.uniform(-18, 18, size=3))
            t_board = np.array(
                [
                    rng.uniform(-70.0, 70.0),
                    rng.uniform(-50.0, 50.0),
                    800.0 + rng.uniform(-40.0, 40.0),
                ]
            )
        left, right = render_checkerboard_pair(rig, texture, R_board, t_board, seed=seed + i)
        left_images.append(left)
        right_images.append(right)
    result = calibrate_stereo_from_images(
        left_images,
        right_images,
        rig.left.K,
        rig.left.dist,
        rig.right.K,
        rig.right.dist,
    )
    R_gt = np.asarray(rig.R, dtype=np.float64)
    T_gt = np.asarray(rig.T, dtype=np.float64).reshape(3)
    R = np.asarray(result["R"], dtype=np.float64)
    T = np.asarray(result["T"], dtype=np.float64).reshape(3)
    cosine = np.clip((np.trace(R.T @ R_gt) - 1.0) / 2.0, -1.0, 1.0)
    return {
        "n_views_requested": n_views,
        "used_views": result["used_views"],
        "rms_reprojection_px": result["rms_reprojection_px"],
        "R": R.tolist(),
        "T": T.tolist(),
        "R_gt": R_gt.tolist(),
        "T_gt": T_gt.tolist(),
        "rotation_error_deg": float(np.rad2deg(np.arccos(cosine))),
        "translation_error_mm": float(np.linalg.norm(T - T_gt)),
        "baseline_error_mm": float(abs(np.linalg.norm(T) - np.linalg.norm(T_gt))),
    }
