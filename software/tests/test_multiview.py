import numpy as np
from scipy.spatial import cKDTree

from specscan.geometry import rotation_matrix
from specscan.multiview import (
    cloud_to_board_frame,
    extract_object_points,
    icp_point_to_point,
    merge_point_clouds,
    transform_points,
)
from specscan.stereo import PointCloud


def test_cloud_to_board_frame_inverts_pose():
    rng = np.random.default_rng(1)
    points = rng.normal(size=(100, 3)) * 30.0
    R = rotation_matrix(10, 20, 30)
    t = np.array([25.0, 0.0, 250.0])
    camera_points = transform_points(points, R, t)
    cloud = PointCloud(points=camera_points, frame="left")
    board = cloud_to_board_frame(cloud, R, t)
    assert np.allclose(board.points, points, atol=1e-9)


def test_extract_object_points_removes_board_plane():
    rng = np.random.default_rng(2)
    object_points = rng.normal(size=(300, 3)) * 8.0
    object_points[:, 2] = -40.0
    board_points = rng.uniform(-60, 60, size=(100, 2))
    board_points = np.column_stack([board_points, np.zeros(len(board_points))])
    board_frame = np.vstack([object_points, board_points])
    R = np.eye(3)
    t = np.array([25.0, 0.0, 250.0])
    camera_points = transform_points(board_frame, R, t)
    cloud = PointCloud(points=camera_points, frame="left")
    extracted = extract_object_points(cloud, R, t, radius_mm=100.0)
    assert len(extracted) == len(object_points)
    assert np.all(extracted.points[:, 2] < -2.0)


def test_merge_reproduces_object_in_board_frame():
    rng = np.random.default_rng(3)
    object_points = rng.normal(size=(600, 3)) * 12.0
    object_points[:, 2] = -40.0
    board_poses = []
    clouds = []
    for i in range(5):
        R = rotation_matrix(4 * i, -3 * i, 2 * i)
        t = np.array([25.0 + i * 0.2, 0.1 * i, 250.0 + i * 0.3])
        board_poses.append((R, t))
        clouds.append(PointCloud(points=transform_points(object_points, R, t), frame="left"))
    result = merge_point_clouds(clouds, board_poses, voxel_mm=1.0)
    assert result.used_views == 5
    assert len(result.cloud) > 100
    tree = cKDTree(result.cloud.points)
    distances, _ = tree.query(object_points)
    assert float(np.mean(distances)) < 2.0


def test_icp_recovers_small_rigid_transform():
    rng = np.random.default_rng(4)
    source = rng.uniform([-30, -20, -10], [30, 20, 10], size=(2000, 3))
    R = rotation_matrix(6, -4, 3)
    t = np.array([3.0, -2.0, 1.0])
    target = (source @ R.T) + t
    R_est, t_est, error = icp_point_to_point(source, target, max_iterations=60)
    assert error < 1.0
    assert np.linalg.norm(t_est - t) < 1.5
