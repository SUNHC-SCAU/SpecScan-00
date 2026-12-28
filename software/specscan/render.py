"""Synthetic marker-board rendering used by calibration and pose tests."""

from __future__ import annotations

import cv2
import numpy as np

from .config import CameraModel, MarkerBoard, StereoRig
from .geometry import apply_pose, project_points
from .markers import marker_corners_board, marker_image


def _board_circle(radius_mm: float, samples: int = 72) -> np.ndarray:
    theta = np.linspace(0.0, 2.0 * np.pi, samples, endpoint=False)
    return np.stack(
        [radius_mm * np.cos(theta), radius_mm * np.sin(theta), np.zeros(samples)], axis=1
    )


def render_board_view(
    camera: CameraModel,
    board: MarkerBoard,
    R_board: np.ndarray,
    t_board: np.ndarray,
    *,
    marker_px: int = 240,
    board_radius_mm: float = 80.0,
    seed: int = 0,
    add_noise: bool = True,
) -> tuple[np.ndarray, dict]:
    """Render a planar marker board in front of a camera at the origin."""

    width, height = camera.width, camera.height
    image = np.full((height, width, 3), 30, dtype=np.uint8)
    circle = apply_pose(_board_circle(board_radius_mm), R_board, t_board)
    circle_px = project_points(circle, camera.K, np.eye(3), np.zeros(3))
    cv2.fillConvexPoly(image, np.round(circle_px).astype(np.int32), (232, 232, 232))

    corners_board = marker_corners_board(board)
    projected: dict[int, np.ndarray] = {}
    draw_order = []
    for marker_id, corners in corners_board.items():
        world = apply_pose(corners, R_board, t_board)
        try:
            uv = project_points(world, camera.K, np.eye(3), np.zeros(3))
        except ValueError:
            continue
        projected[marker_id] = uv
        draw_order.append((float(np.mean(world[:, 2])), marker_id, corners, uv))
    draw_order.sort(key=lambda item: item[0], reverse=True)
    for _, marker_id, _corners, uv in draw_order:
        texture = marker_image(board.dictionary_name, marker_id, marker_px)
        side = texture.shape[0]
        src = np.float32([[0, 0], [side - 1, 0], [side - 1, side - 1], [0, side - 1]])
        H = cv2.getPerspectiveTransform(src, np.float32(uv))
        warped = cv2.warpPerspective(texture, H, (width, height), flags=cv2.INTER_LINEAR)
        mask = cv2.warpPerspective(
            np.full((side, side), 255, dtype=np.uint8),
            H,
            (width, height),
            flags=cv2.INTER_NEAREST,
        )
        image[mask > 0] = cv2.cvtColor(warped, cv2.COLOR_GRAY2BGR)[mask > 0]
    if add_noise:
        rng = np.random.default_rng(seed + 1000)
        image = np.clip(image.astype(np.float32) + rng.normal(0.0, 1.8, image.shape), 0, 255).astype(np.uint8)
    return image, {"projected_corners": projected, "R_board": R_board, "t_board": t_board}


def render_board_pair(
    rig: StereoRig,
    board: MarkerBoard,
    R_board_left: np.ndarray,
    t_board_left: np.ndarray,
    **kwargs,
) -> dict:
    """Render the same board from the left and right cameras of a rig."""

    R = np.asarray(rig.R, dtype=np.float64)
    T = np.asarray(rig.T, dtype=np.float64).reshape(3)
    R_board_right = R @ np.asarray(R_board_left, dtype=np.float64)
    t_board_right = R @ np.asarray(t_board_left, dtype=np.float64).reshape(3) + T
    left, left_meta = render_board_view(
        rig.left, board, R_board_left, t_board_left, seed=kwargs.pop("seed", 0), **kwargs
    )
    right, right_meta = render_board_view(
        rig.right, board, R_board_right, t_board_right, seed=kwargs.pop("seed", 1) + 1, **kwargs
    )
    return {
        "left": left,
        "right": right,
        "left_meta": left_meta,
        "right_meta": right_meta,
        "t_board_right": t_board_right,
        "R_board_right": R_board_right,
    }


def board_pose_front(
    distance_mm: float = 250.0,
    x_mm: float = 25.0,
    y_mm: float = 0.0,
    tilt_x_deg: float = 0.0,
    tilt_y_deg: float = 0.0,
    tilt_z_deg: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """A board pose in front of a left camera with its marker face visible."""

    from .geometry import rotation_matrix

    # In this board frame the marker face is visible from the -z side; the
    # identity orientation at positive z is the nominal front view.
    R = rotation_matrix(tilt_x_deg, tilt_y_deg, tilt_z_deg)
    t = np.array([x_mm, y_mm, distance_mm], dtype=np.float64)
    return R, t


def random_texture(size: int = 512, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    texture = rng.integers(0, 256, size=(size, size), dtype=np.uint8)
    texture = cv2.GaussianBlur(texture, (0, 0), 1.6)
    # Add some larger blobs so SGBM has multi-scale texture.
    for _ in range(60):
        center = (int(rng.integers(0, size)), int(rng.integers(0, size)))
        radius = int(rng.integers(8, size // 8))
        value = int(rng.integers(0, 256))
        cv2.circle(texture, center, radius, value, -1)
    return texture


def render_textured_plane_view(
    camera: CameraModel,
    texture: np.ndarray,
    R_plane: np.ndarray,
    t_plane: np.ndarray,
    size_mm: float = 80.0,
    seed: int = 0,
) -> np.ndarray:
    """Render a square textured plane with its visible side toward the camera."""

    width, height = camera.width, camera.height
    half = size_mm / 2.0
    corners = np.array(
        [[-half, -half, 0.0], [half, -half, 0.0], [half, half, 0.0], [-half, half, 0.0]],
        dtype=np.float64,
    )
    corners_world = (corners @ np.asarray(R_plane, dtype=np.float64).T) + np.asarray(
        t_plane, dtype=np.float64
    ).reshape(1, 3)
    corners_px = project_points(corners_world, camera.K, np.eye(3), np.zeros(3))
    h, w = texture.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    H = cv2.getPerspectiveTransform(src, np.float32(corners_px))
    warped = cv2.warpPerspective(texture, H, (width, height), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(
        np.full((h, w), 255, dtype=np.uint8), H, (width, height), flags=cv2.INTER_NEAREST
    )
    image = np.full((height, width), 35, dtype=np.uint8)
    image[mask > 0] = warped[mask > 0]
    if seed:
        rng = np.random.default_rng(seed)
        image = np.clip(image.astype(np.float32) + rng.normal(0.0, 1.2, image.shape), 0, 255).astype(np.uint8)
    return cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)


def render_textured_plane_pair(
    rig: StereoRig,
    texture: np.ndarray,
    R_plane_left: np.ndarray,
    t_plane_left: np.ndarray,
    size_mm: float = 80.0,
    seed: int = 0,
) -> tuple[np.ndarray, np.ndarray]:
    R = np.asarray(rig.R, dtype=np.float64)
    T = np.asarray(rig.T, dtype=np.float64).reshape(3)
    R_right = R @ np.asarray(R_plane_left, dtype=np.float64)
    t_right = R @ np.asarray(t_plane_left, dtype=np.float64).reshape(3) + T
    left = render_textured_plane_view(rig.left, texture, R_plane_left, t_plane_left, size_mm=size_mm, seed=seed)
    right = render_textured_plane_view(rig.right, texture, R_right, t_right, size_mm=size_mm, seed=seed + 1)
    return left, right


def overlay_textured_plane(
    base_image: np.ndarray,
    camera: CameraModel,
    texture: np.ndarray,
    R_plane: np.ndarray,
    t_plane: np.ndarray,
    size_mm: float = 30.0,
) -> np.ndarray:
    """Draw a textured square plane over an existing image."""

    output = base_image.copy()
    half = size_mm / 2.0
    corners = np.array(
        [[-half, -half, 0.0], [half, -half, 0.0], [half, half, 0.0], [-half, half, 0.0]],
        dtype=np.float64,
    )
    corners_world = (corners @ np.asarray(R_plane, dtype=np.float64).T) + np.asarray(
        t_plane, dtype=np.float64
    ).reshape(1, 3)
    try:
        corners_px = project_points(corners_world, camera.K, np.eye(3), np.zeros(3))
    except ValueError:
        return output
    h, w = texture.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    H = cv2.getPerspectiveTransform(src, np.float32(corners_px))
    warped = cv2.warpPerspective(texture, H, (camera.width, camera.height), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(
        np.full((h, w), 255, dtype=np.uint8),
        H,
        (camera.width, camera.height),
        flags=cv2.INTER_NEAREST,
    )
    output[mask > 0] = cv2.cvtColor(warped, cv2.COLOR_GRAY2BGR)[mask > 0]
    return output
