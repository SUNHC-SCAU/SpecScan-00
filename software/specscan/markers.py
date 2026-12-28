"""ArUco marker detection, marker-board pose and multi-view pose estimation."""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .config import CameraModel, MarkerBoard, StereoRig
from .geometry import apply_pose, project_points, triangulate_stereo


@dataclass(frozen=True)
class Detection:
    marker_id: int
    corners: np.ndarray
    center: np.ndarray


@dataclass
class MarkerRelativePose:
    R: np.ndarray
    T: np.ndarray
    baseline_mm: float
    rotation_deg: float
    per_marker: list[dict]
    used_ids: list[int]
    max_reproj_px: float


def projected_quad_center(corners: np.ndarray) -> np.ndarray:
    pts = np.asarray(corners, dtype=np.float64).reshape(4, 2)
    p0, p1, p2, p3 = [np.array([x, y, 1.0]) for x, y in pts]
    line_a = np.cross(p0, p2)
    line_b = np.cross(p1, p3)
    center_h = np.cross(line_a, line_b)
    if abs(center_h[2]) < 1e-12:
        return pts.mean(axis=0)
    return center_h[:2] / center_h[2]


def get_dictionary(name: str = "DICT_4X4_50"):
    if not hasattr(cv2.aruco, name):
        raise ValueError(f"Unknown ArUco dictionary: {name}")
    return cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))


def marker_image(dictionary_name: str, marker_id: int, side_px: int = 240) -> np.ndarray:
    dictionary = get_dictionary(dictionary_name)
    image = cv2.aruco.generateImageMarker(dictionary, int(marker_id), int(side_px))
    if image is None:
        raise RuntimeError("OpenCV did not generate a marker image")
    return image


def marker_corners_local(marker_size_mm: float) -> np.ndarray:
    s = marker_size_mm / 2.0
    return np.array(
        [[-s, -s, 0.0], [s, -s, 0.0], [s, s, 0.0], [-s, s, 0.0]],
        dtype=np.float64,
    )


def marker_corners_board(board: MarkerBoard) -> dict[int, np.ndarray]:
    local = marker_corners_local(board.marker_size_mm)
    result: dict[int, np.ndarray] = {}
    for marker_id, center in zip(board.marker_ids, board.centers_mm):
        result[int(marker_id)] = local + np.asarray(center, dtype=np.float64).reshape(1, 3)
    return result


def marker_centers_board(board: MarkerBoard) -> dict[int, np.ndarray]:
    return {
        int(mid): np.asarray(center, dtype=np.float64).reshape(3)
        for mid, center in zip(board.marker_ids, board.centers_mm)
    }


def detect_markers(
    image: np.ndarray,
    dictionary_name: str = "DICT_4X4_50",
    allowed_ids: tuple[int, ...] | None = None,
) -> list[Detection]:
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    params.adaptiveThreshWinSizeMax = 53
    detector = cv2.aruco.ArucoDetector(get_dictionary(dictionary_name), params)
    corners, ids, _ = detector.detectMarkers(gray)
    if ids is None or len(ids) == 0:
        return []
    result: list[Detection] = []
    for c, ident in zip(corners, ids.reshape(-1)):
        marker_id = int(ident)
        if allowed_ids is not None and marker_id not in allowed_ids:
            continue
        pts = np.asarray(c, dtype=np.float64).reshape(4, 2)
        result.append(Detection(marker_id=marker_id, corners=pts, center=projected_quad_center(pts)))
    result.sort(key=lambda d: d.marker_id)
    return result


def draw_detections(image: np.ndarray, detections: list[Detection]) -> np.ndarray:
    out = image.copy()
    for det in detections:
        pts = np.round(det.corners).astype(np.int32).reshape(-1, 1, 2)
        cv2.polylines(out, [pts], True, (0, 220, 0), 2)
        center = tuple(np.round(det.center).astype(int))
        cv2.circle(out, center, 4, (0, 0, 255), -1)
        cv2.putText(
            out,
            str(det.marker_id),
            (center[0] + 8, center[1] - 8),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 220, 0),
            2,
            cv2.LINE_AA,
        )
    return out


def marker_mask(
    image_shape: tuple[int, int],
    detections: list[Detection],
    margin_px: int = 6,
) -> np.ndarray:
    """Binary mask of marker regions, used to remove marker pixels from stereo."""

    height, width = image_shape[:2]
    mask = np.zeros((height, width), dtype=np.uint8)
    for detection in detections:
        corners = np.round(detection.corners).astype(np.int32).reshape(-1, 1, 2)
        cv2.fillPoly(mask, [corners], 255)
    if margin_px > 0:
        kernel = cv2.getStructuringElement(
            cv2.MORPH_RECT, (2 * int(margin_px) + 1, 2 * int(margin_px) + 1)
        )
        mask = cv2.dilate(mask, kernel)
    return mask


def detection_dict(detections: list[Detection]) -> dict[int, np.ndarray]:
    return {d.marker_id: d.center.copy() for d in detections}


def _reprojection_error(obj: np.ndarray, image_points: np.ndarray, rvec, tvec, camera: CameraModel) -> float:
    projected, _ = cv2.projectPoints(obj, rvec, tvec, camera.K, camera.dist)
    diff = projected.reshape(-1, 2) - image_points.reshape(-1, 2)
    return float(np.sqrt(np.mean(np.sum(diff * diff, axis=1))))


def solve_marker_pose(
    corners: np.ndarray,
    camera: CameraModel,
    marker_size_mm: float,
) -> tuple[np.ndarray, np.ndarray, float]:
    """Solve one marker pose with the IPPE planar method."""

    obj = marker_corners_local(marker_size_mm)
    image_points = np.asarray(corners, dtype=np.float64).reshape(4, 2)
    ok, rvec, tvec = cv2.solvePnP(
        obj,
        image_points.reshape(-1, 1, 2),
        camera.K,
        camera.dist,
        flags=cv2.SOLVEPNP_IPPE,
    )
    if not ok:
        raise RuntimeError("solvePnP failed for marker")
    R, _ = cv2.Rodrigues(np.asarray(rvec, dtype=np.float64).reshape(3))
    t = np.asarray(tvec, dtype=np.float64).reshape(3)
    error = _reprojection_error(obj, image_points, rvec, tvec, camera)
    return R, t, error


def _average_rotations(rotations: list[np.ndarray]) -> np.ndarray:
    mean = np.mean([np.asarray(R, dtype=np.float64) for R in rotations], axis=0)
    U, _, Vt = np.linalg.svd(mean)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1.0
        R = U @ Vt
    return R


def solve_board_pose(
    detections: list[Detection],
    board: MarkerBoard,
    camera: CameraModel,
    max_reproj_px: float = 5.0,
) -> tuple[np.ndarray, np.ndarray, float, list[int]]:
    """Solve the board pose from all visible markers.

    The board frame is the marker board local frame; the returned pose maps
    board coordinates to camera coordinates: X_cam = R X_board + t.
    """

    if not detections:
        raise RuntimeError("No marker detections")
    known = marker_corners_board(board)
    by_id = {d.marker_id: d for d in detections if d.marker_id in known}
    if not by_id:
        raise RuntimeError("No board markers detected")
    first_id = sorted(by_id)[0]
    first = by_id[first_id]
    R_marker, t_marker, _ = solve_marker_pose(first.corners, camera, board.marker_size_mm)
    center = np.asarray(
        board.centers_mm[list(board.marker_ids).index(first_id)], dtype=np.float64
    ).reshape(3)
    R0 = R_marker
    t0 = t_marker - R0 @ center
    rvec0, _ = cv2.Rodrigues(R0)
    tvec0 = t0.reshape(3, 1)

    obj = np.vstack([known[mid] for mid in sorted(by_id)])
    img = np.vstack([by_id[mid].corners for mid in sorted(by_id)]).reshape(-1, 2)
    ok, rvec, tvec = cv2.solvePnP(
        obj,
        img.reshape(-1, 1, 2),
        camera.K,
        camera.dist,
        rvec0,
        tvec0,
        useExtrinsicGuess=True,
        flags=cv2.SOLVEPNP_ITERATIVE,
    )
    if not ok:
        raise RuntimeError("solvePnP failed for marker board")
    error = _reprojection_error(obj, img, rvec, tvec, camera)
    if error > max_reproj_px:
        # Try IPPE on all points; it often recovers a different local minimum.
        try:
            ok2, rvec2, tvec2 = cv2.solvePnP(
                obj,
                img.reshape(-1, 1, 2),
                camera.K,
                camera.dist,
                flags=cv2.SOLVEPNP_IPPE,
            )
            if ok2:
                error2 = _reprojection_error(obj, img, rvec2, tvec2, camera)
                if error2 < error:
                    rvec, tvec, error = rvec2, tvec2, error2
        except cv2.error:
            pass
    R, _ = cv2.Rodrigues(np.asarray(rvec, dtype=np.float64).reshape(3))
    t = np.asarray(tvec, dtype=np.float64).reshape(3)
    return R, t, float(error), sorted(by_id)


def relative_pose_from_markers(
    left_detections: list[Detection],
    right_detections: list[Detection],
    left_camera: CameraModel,
    right_camera: CameraModel,
    marker_size_mm: float,
    max_reproj_px: float = 5.0,
) -> MarkerRelativePose:
    """Estimate left-to-right camera pose from markers on a common rigid board."""

    left = {d.marker_id: d for d in left_detections}
    right = {d.marker_id: d for d in right_detections}
    ids = sorted(set(left) & set(right))
    rows: list[dict] = []
    for mid in ids:
        R1, t1, e1 = solve_marker_pose(left[mid].corners, left_camera, marker_size_mm)
        R2, t2, e2 = solve_marker_pose(right[mid].corners, right_camera, marker_size_mm)
        if e1 > max_reproj_px or e2 > max_reproj_px:
            continue
        R_rel = R2 @ R1.T
        t_rel = t2 - R_rel @ t1
        rows.append(
            {
                "marker_id": int(mid),
                "R": R_rel,
                "T": t_rel,
                "left_reproj_px": float(e1),
                "right_reproj_px": float(e2),
            }
        )
    if not rows:
        raise RuntimeError("No common markers with acceptable reprojection error")
    R_mean = _average_rotations([row["R"] for row in rows])
    T_mean = np.mean([row["T"] for row in rows], axis=0)
    for row in rows:
        rel = row["R"].T @ R_mean
        angle = np.rad2deg(np.arccos(np.clip((np.trace(rel) - 1.0) / 2.0, -1.0, 1.0)))
        row["rotation_deviation_deg"] = float(angle)
        row["translation_deviation_mm"] = float(np.linalg.norm(row["T"] - T_mean))
    return MarkerRelativePose(
        R=R_mean,
        T=T_mean,
        baseline_mm=float(np.linalg.norm(T_mean)),
        rotation_deg=float(
            np.rad2deg(np.arccos(np.clip((np.trace(R_mean) - 1.0) / 2.0, -1.0, 1.0)))
        ),
        per_marker=rows,
        used_ids=[row["marker_id"] for row in rows],
        max_reproj_px=float(max_reproj_px),
    )


def triangulate_marker_corners(
    left_detections: list[Detection],
    right_detections: list[Detection],
    rig: StereoRig,
    marker_size_mm: float,
) -> dict[int, np.ndarray]:
    """Triangulate all visible marker corners in the left camera frame."""

    left = {d.marker_id: d for d in left_detections}
    right = {d.marker_id: d for d in right_detections}
    ids = sorted(set(left) & set(right))
    P_left = rig.projection_left()
    P_right = rig.projection_right()
    result: dict[int, np.ndarray] = {}
    for mid in ids:
        pts_left = rig.left.undistort_points(left[mid].corners)
        pts_right = rig.right.undistort_points(right[mid].corners)
        result[mid] = triangulate_stereo(P_left, P_right, pts_left, pts_right)
    return result


def marker_side_lengths(corners: dict[int, np.ndarray]) -> dict[int, list[float]]:
    result: dict[int, list[float]] = {}
    for mid, pts in corners.items():
        pts = np.asarray(pts, dtype=np.float64).reshape(4, 3)
        result[int(mid)] = [
            float(np.linalg.norm(pts[(i + 1) % 4] - pts[i])) for i in range(4)
        ]
    return result


def marker_center_distances(corners: dict[int, np.ndarray]) -> dict[tuple[int, int], float]:
    centers = {
        int(mid): np.asarray(pts, dtype=np.float64).reshape(4, 3).mean(axis=0)
        for mid, pts in corners.items()
    }
    ids = sorted(centers)
    result: dict[tuple[int, int], float] = {}
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            result[(a, b)] = float(np.linalg.norm(centers[a] - centers[b]))
    return result
