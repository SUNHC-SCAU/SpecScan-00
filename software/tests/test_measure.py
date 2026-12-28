import numpy as np

from specscan.measure import (
    convex_hull_volume_area,
    fit_plane_pca,
    fit_sphere,
    measure_cloud,
    oriented_bounding_box,
)
from specscan.geometry import rotation_matrix


def test_obb_of_rotated_box():
    rng = np.random.default_rng(5)
    dims = np.array([60.0, 40.0, 20.0])
    points = rng.uniform(-dims / 2.0, dims / 2.0, size=(4000, 3))
    R = rotation_matrix(12, 25, -8)
    rotated = points @ R.T
    obb = oriented_bounding_box(rotated)
    assert np.allclose(np.sort(obb.extents_mm), np.sort(dims), atol=2.0)


def test_sphere_and_plane_fits():
    rng = np.random.default_rng(6)
    center = np.array([1.0, 2.0, 3.0])
    radius = 10.0
    directions = rng.normal(size=(500, 3))
    directions /= np.linalg.norm(directions, axis=1, keepdims=True)
    points = center + radius * directions
    sphere = fit_sphere(points)
    assert np.linalg.norm(np.asarray(sphere["center_mm"]) - center) < 0.05
    assert abs(sphere["radius_mm"] - radius) < 0.05
    xy = rng.uniform(-20, 20, size=(400, 2))
    plane_points = np.column_stack([xy, 5.0 + rng.normal(0, 0.05, size=len(xy))])
    plane = fit_plane_pca(plane_points)
    assert abs(abs(plane["normal"][2]) - 1.0) < 1e-6
    assert plane["rms_mm"] < 0.1


def test_convex_hull_and_measure_summary():
    corners = np.array(
        [[x, y, z] for x in (0.0, 10.0) for y in (0.0, 10.0) for z in (0.0, 10.0)]
    )
    hull = convex_hull_volume_area(corners)
    assert abs(hull["volume_mm3"] - 1000.0) < 1.0
    assert abs(hull["area_mm2"] - 600.0) < 1.0
    summary = measure_cloud(corners)
    assert summary["n_points"] == 8
    assert "oriented_bounding_box" in summary

