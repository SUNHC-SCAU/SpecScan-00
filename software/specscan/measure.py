"""Dimensional measurements on object point clouds."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial import ConvexHull, QhullError


@dataclass
class OBB:
    center: np.ndarray
    axes: np.ndarray
    extents_mm: np.ndarray

    def as_dict(self) -> dict:
        dims = np.sort(np.asarray(self.extents_mm, dtype=np.float64))
        return {
            "center_mm": np.asarray(self.center, dtype=np.float64).tolist(),
            "axes": np.asarray(self.axes, dtype=np.float64).tolist(),
            "extents_mm": np.asarray(self.extents_mm, dtype=np.float64).tolist(),
            "dimensions_sorted_mm": dims.tolist(),
        }


def oriented_bounding_box(points: np.ndarray) -> OBB:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if len(pts) < 4:
        raise ValueError("Need at least four points for an oriented bounding box")
    center = pts.mean(axis=0)
    centered = pts - center
    cov = (centered.T @ centered) / max(len(centered) - 1, 1)
    eigenvalues, eigenvectors = np.linalg.eigh(cov)
    order = np.argsort(eigenvalues)[::-1]
    axes = eigenvectors[:, order].T
    sorted_values = eigenvalues[order]
    # A flat plate or square makes the in-plane PCA axes ill-conditioned.  Use
    # the 2-D minimum-area rectangle on the two largest variance axes instead.
    if sorted_values[2] / max(sorted_values[1], 1e-12) < 0.1:
        u1 = eigenvectors[:, order[0]]
        u2 = eigenvectors[:, order[1]]
        normal = eigenvectors[:, order[2]]
        coords = centered @ np.column_stack([u1, u2])
        width, height, angle = _minimum_area_rectangle_angle(coords)
        a2 = np.array([np.cos(angle), np.sin(angle)], dtype=np.float64)
        b2 = np.array([-np.sin(angle), np.cos(angle)], dtype=np.float64)
        ext_a = float(np.ptp(coords @ a2))
        ext_b = float(np.ptp(coords @ b2))
        thickness = float(np.ptp(centered @ normal))
        axis_a = u1 * a2[0] + u2 * a2[1]
        axis_b = u1 * b2[0] + u2 * b2[1]
        axes = np.vstack([axis_a, axis_b, normal])
        if np.linalg.det(axes) < 0:
            axes[-1, :] *= -1.0
        return OBB(center=center, axes=axes, extents_mm=np.array([ext_a, ext_b, thickness]))
    if np.linalg.det(axes) < 0:
        axes[-1, :] *= -1.0
    projected = centered @ axes.T
    extents = projected.max(axis=0) - projected.min(axis=0)
    return OBB(center=center, axes=axes, extents_mm=extents)


def _minimum_area_rectangle_angle(points2d: np.ndarray) -> tuple[float, float, float]:
    """Return the best edge angle for a 2-D minimum-area bounding rectangle."""

    pts = np.asarray(points2d, dtype=np.float64).reshape(-1, 2)
    if len(pts) < 3:
        raise ValueError("Need at least three points for a 2-D rectangle")
    hull = ConvexHull(pts)
    hull_points = pts[hull.vertices]
    best_area = float("inf")
    best_angle = 0.0
    for index in range(len(hull_points)):
        edge = hull_points[(index + 1) % len(hull_points)] - hull_points[index]
        angle = float(np.arctan2(edge[1], edge[0]))
        a = np.array([np.cos(angle), np.sin(angle)])
        b = np.array([-np.sin(angle), np.cos(angle)])
        ext_a = float(np.ptp(pts @ a))
        ext_b = float(np.ptp(pts @ b))
        area = ext_a * ext_b
        if area < best_area:
            best_area = area
            best_angle = angle
    a = np.array([np.cos(best_angle), np.sin(best_angle)])
    b = np.array([-np.sin(best_angle), np.cos(best_angle)])
    return float(np.ptp(pts @ a)), float(np.ptp(pts @ b)), best_angle


def axis_aligned_bounds(points: np.ndarray) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if not len(pts):
        raise ValueError("Empty point cloud")
    return {
        "min_mm": pts.min(axis=0).tolist(),
        "max_mm": pts.max(axis=0).tolist(),
        "span_mm": (pts.max(axis=0) - pts.min(axis=0)).tolist(),
    }


def fit_plane_pca(points: np.ndarray) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if len(pts) < 3:
        raise ValueError("Need at least three points for a plane")
    center = pts.mean(axis=0)
    centered = pts - center
    cov = centered.T @ centered
    _, eigenvectors = np.linalg.eigh(cov)
    normal = eigenvectors[:, 0]
    distances = centered @ normal
    return {
        "center_mm": center.tolist(),
        "normal": normal.tolist(),
        "rms_mm": float(np.sqrt(np.mean(distances**2))),
        "max_abs_mm": float(np.max(np.abs(distances))),
    }


def fit_sphere(points: np.ndarray) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if len(pts) < 4:
        raise ValueError("Need at least four points for a sphere fit")
    A = np.hstack([2.0 * pts, np.ones((len(pts), 1))])
    b = np.sum(pts * pts, axis=1)
    solution, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
    center = solution[:3]
    radius = float(np.sqrt(max(solution[3] + center @ center, 0.0)))
    residuals = np.linalg.norm(pts - center, axis=1) - radius
    return {
        "center_mm": center.tolist(),
        "radius_mm": radius,
        "rms_mm": float(np.sqrt(np.mean(residuals**2))),
        "max_abs_mm": float(np.max(np.abs(residuals))),
    }


def convex_hull_volume_area(points: np.ndarray) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    try:
        hull = ConvexHull(pts)
    except QhullError as exc:
        return {"error": str(exc)}
    return {"volume_mm3": float(hull.volume), "area_mm2": float(hull.area), "vertices": int(len(hull.vertices))}


def measure_cloud(points: np.ndarray, include_hull: bool = True) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    if len(pts) < 4:
        return {"n_points": int(len(pts)), "error": "Too few points"}
    obb = oriented_bounding_box(pts)
    result = {
        "n_points": int(len(pts)),
        "centroid_mm": pts.mean(axis=0).tolist(),
        "axis_aligned_bounds": axis_aligned_bounds(pts),
        "oriented_bounding_box": obb.as_dict(),
    }
    if include_hull:
        result["convex_hull"] = convex_hull_volume_area(pts)
    return result


def pairwise_distances(points: np.ndarray) -> dict:
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 3)
    out = {}
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            out[f"{i}-{j}"] = float(np.linalg.norm(pts[i] - pts[j]))
    return out
