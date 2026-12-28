"""Geometry utilities shared by calibration, reconstruction and measurement."""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np


def rotation_matrix(rx_deg: float = 0.0, ry_deg: float = 0.0, rz_deg: float = 0.0) -> np.ndarray:
    """R = Rz @ Ry @ Rx, angles in degrees."""

    rx, ry, rz = np.deg2rad([rx_deg, ry_deg, rz_deg])
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    Ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    Rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)
    return Rz @ Ry @ Rx


def apply_pose(points: np.ndarray, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    return (points @ np.asarray(R, dtype=np.float64).T) + np.asarray(t, dtype=np.float64).reshape(1, 3)


def invert_pose(R: np.ndarray, t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    R = np.asarray(R, dtype=np.float64)
    t = np.asarray(t, dtype=np.float64).reshape(3)
    R_inv = R.T
    return R_inv, -R_inv @ t


def compose_pose(
    R1: np.ndarray, t1: np.ndarray, R2: np.ndarray, t2: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return the pose X -> R1 (R2 X + t2) + t1."""

    R1 = np.asarray(R1, dtype=np.float64)
    R2 = np.asarray(R2, dtype=np.float64)
    t1 = np.asarray(t1, dtype=np.float64).reshape(3)
    t2 = np.asarray(t2, dtype=np.float64).reshape(3)
    return R1 @ R2, R1 @ t2 + t1


def camera_projection(K: np.ndarray, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    return np.asarray(K, dtype=np.float64) @ np.hstack(
        [np.asarray(R, dtype=np.float64), np.asarray(t, dtype=np.float64).reshape(3, 1)]
    )


def project_points(points: np.ndarray, K: np.ndarray, R: np.ndarray, t: np.ndarray) -> np.ndarray:
    points = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    P = camera_projection(K, R, t)
    homogeneous = np.hstack([points, np.ones((len(points), 1))])
    projected = homogeneous @ P.T
    z = projected[:, 2:3]
    if np.any(np.abs(z) < 1e-12):
        raise ValueError("Point lies on the camera plane")
    return projected[:, :2] / z


def triangulate_dlt(projections: Iterable[np.ndarray], observations: np.ndarray) -> np.ndarray:
    P_list = [np.asarray(P, dtype=np.float64) for P in projections]
    obs = np.asarray(observations, dtype=np.float64).reshape(len(P_list), 2)
    if len(P_list) < 2:
        raise ValueError("At least two views are required")
    rows = []
    for P, (u, v) in zip(P_list, obs):
        rows.append(u * P[2] - P[0])
        rows.append(v * P[2] - P[1])
    A = np.asarray(rows, dtype=np.float64)
    _, _, vt = np.linalg.svd(A)
    X = vt[-1]
    if abs(X[3]) < 1e-12:
        raise ValueError("Degenerate triangulation")
    return X[:3] / X[3]


def triangulate_stereo(
    P_left: np.ndarray,
    P_right: np.ndarray,
    pts_left: np.ndarray,
    pts_right: np.ndarray,
) -> np.ndarray:
    left = np.asarray(pts_left, dtype=np.float64).reshape(-1, 2)
    right = np.asarray(pts_right, dtype=np.float64).reshape(-1, 2)
    if len(left) != len(right):
        raise ValueError("Correspondence count mismatch")
    return np.vstack(
        [triangulate_dlt([P_left, P_right], np.vstack([l, r])) for l, r in zip(left, right)]
    )


def triangulate_points(
    P_left: np.ndarray,
    P_right: np.ndarray,
    pts_left: np.ndarray,
    pts_right: np.ndarray,
) -> np.ndarray:
    return triangulate_stereo(P_left, P_right, pts_left, pts_right)


def rigid_transform(src: np.ndarray, dst: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    src = np.asarray(src, dtype=np.float64).reshape(-1, 3)
    dst = np.asarray(dst, dtype=np.float64).reshape(-1, 3)
    if src.shape != dst.shape or len(src) < 3:
        raise ValueError("Need at least three corresponding 3D points")
    src_mean = src.mean(axis=0)
    dst_mean = dst.mean(axis=0)
    H = (src - src_mean).T @ (dst - dst_mean)
    U, _, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1.0
        R = Vt.T @ U.T
    t = dst_mean - R @ src_mean
    return R, t


def similarity_transform(src: np.ndarray, dst: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Umeyama similarity alignment dst ~= s R src + t."""

    src = np.asarray(src, dtype=np.float64).reshape(-1, 3)
    dst = np.asarray(dst, dtype=np.float64).reshape(-1, 3)
    if src.shape != dst.shape or len(src) < 3:
        raise ValueError("Need at least three corresponding 3D points")
    mu_src = src.mean(axis=0)
    mu_dst = dst.mean(axis=0)
    X = src - mu_src
    Y = dst - mu_dst
    cov = (Y.T @ X) / len(src)
    U, D, Vt = np.linalg.svd(cov)
    S = np.eye(3, dtype=np.float64)
    if np.linalg.det(U) * np.linalg.det(Vt) < 0:
        S[2, 2] = -1.0
    R = U @ S @ Vt
    var_src = float(np.mean(np.sum(X * X, axis=1)))
    if var_src < 1e-12:
        raise ValueError("Degenerate source point cloud")
    scale = float(np.trace(np.diag(D) @ S) / var_src)
    t = mu_dst - scale * R @ mu_src
    return R, t, scale


def rotation_error_deg(R_est: np.ndarray, R_gt: np.ndarray) -> float:
    relative = np.asarray(R_est, dtype=np.float64).T @ np.asarray(R_gt, dtype=np.float64)
    cosine = np.clip((np.trace(relative) - 1.0) / 2.0, -1.0, 1.0)
    return float(np.rad2deg(np.arccos(cosine)))


def point_to_point_distances(points_a: np.ndarray, points_b: np.ndarray) -> np.ndarray:
    a = np.asarray(points_a, dtype=np.float64).reshape(-1, 3)
    b = np.asarray(points_b, dtype=np.float64).reshape(-1, 3)
    if len(a) != len(b):
        raise ValueError("Point counts differ")
    return np.linalg.norm(a - b, axis=1)


def rms(values: Iterable[float]) -> float:
    values = np.asarray(list(values), dtype=np.float64)
    return float(np.sqrt(np.mean(values**2))) if len(values) else float("nan")


def percentile_summary(values: Iterable[float]) -> dict[str, float]:
    values = np.asarray(list(values), dtype=np.float64)
    if not len(values):
        return {"n": 0, "mean": float("nan"), "median": float("nan"), "p95": float("nan"), "max": float("nan"), "rms": float("nan")}
    return {
        "n": int(len(values)),
        "mean": float(values.mean()),
        "median": float(np.median(values)),
        "p95": float(np.percentile(values, 95)),
        "max": float(values.max()),
        "rms": rms(values),
    }

