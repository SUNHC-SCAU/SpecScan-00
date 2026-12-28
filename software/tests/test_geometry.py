import numpy as np
import pytest

from specscan.config import default_rig
from specscan.geometry import (
    apply_pose,
    invert_pose,
    project_points,
    rigid_transform,
    rotation_error_deg,
    rotation_matrix,
    similarity_transform,
    triangulate_dlt,
)


def test_pose_roundtrip():
    R = rotation_matrix(10, 20, 30)
    t = np.array([5.0, -3.0, 2.0])
    points = np.array([[1.0, 2.0, 3.0], [-4.0, 5.0, 6.0]])
    moved = apply_pose(points, R, t)
    R_inv, t_inv = invert_pose(R, t)
    back = apply_pose(moved, R_inv, t_inv)
    assert np.allclose(back, points, atol=1e-9)


def test_projection_and_triangulation():
    rig = default_rig()
    X = np.array([25.0, 0.0, 250.0])
    uv_left = rig.left.project(X.reshape(1, 3))[0]
    X_right = rig.R @ X + rig.T
    uv_right = rig.right.project(X_right.reshape(1, 3))[0]
    P_left = rig.projection_left()
    P_right = rig.projection_right()
    estimate = triangulate_dlt([P_left, P_right], np.vstack([uv_left, uv_right]))
    assert np.linalg.norm(estimate - X) < 1e-6


def test_projection_uses_positive_depth():
    rig = default_rig()
    with pytest.raises(ValueError):
        rig.left.project(np.array([[0.0, 0.0, -1.0]]))


def test_rigid_and_similarity_transform():
    rng = np.random.default_rng(42)
    src = rng.normal(size=(30, 3)) * 20.0
    R = rotation_matrix(7, -12, 4)
    t = np.array([3.0, -2.0, 9.0])
    dst = (src @ R.T) + t
    R_est, t_est = rigid_transform(src, dst)
    assert rotation_error_deg(R_est, R) < 1e-5
    assert np.linalg.norm(t_est - t) < 1e-6
    scale = 1.7
    dst2 = scale * (src @ R.T) + t
    R_est2, t_est2, scale_est = similarity_transform(src, dst2)
    assert abs(scale_est - scale) < 1e-6
    assert rotation_error_deg(R_est2, R) < 1e-5
    assert np.linalg.norm(t_est2 - t) < 1e-6
