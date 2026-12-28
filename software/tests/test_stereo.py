import numpy as np

from specscan.config import default_rig
from specscan.render import random_texture, render_textured_plane_pair
from specscan.stereo import (
    crop_cloud,
    disparity_sgbm,
    point_cloud_from_stereo,
    rectify,
    voxel_downsample,
)


def test_sgbm_recovers_known_plane_depth():
    rig = default_rig()
    texture = random_texture(512, seed=7)
    depth_mm = 250.0
    R = np.eye(3)
    t = np.array([rig.baseline_mm / 2.0, 0.0, depth_mm])
    left, right = render_textured_plane_pair(rig, texture, R, t, size_mm=80.0, seed=11)
    rect = rectify(rig, left, right)
    disparity = disparity_sgbm(rect.left, rect.right, num_disparities=320, block_size=5)
    expected = rig.left.fx * rig.baseline_mm / depth_mm
    valid = np.isfinite(disparity) & (disparity > 1.0)
    assert valid.sum() > 50_000
    assert abs(float(np.median(disparity[valid])) - expected) < 2.0

    cloud, _, _ = point_cloud_from_stereo(
        rig, left, right, num_disparities=320, block_size=5
    )
    cropped = crop_cloud(cloud, x_range=(0.0, 50.0), y_range=(-30.0, 30.0), z_range=(200.0, 300.0))
    pts = np.asarray(cropped.points)
    central = pts[(np.abs(pts[:, 0] - 25.0) < 30.0) & (np.abs(pts[:, 1]) < 30.0)]
    assert len(central) > 20_000
    assert abs(float(np.median(central[:, 2])) - depth_mm) < 1.0
    assert float(np.mean(np.abs(central[:, 2] - depth_mm))) < 0.5


def test_voxel_downsample_reduces_points():
    rng = np.random.default_rng(3)
    points = rng.normal(size=(5000, 3))
    colors = np.full((5000, 3), 120, dtype=np.uint8)
    down, down_colors = voxel_downsample(points, colors, voxel_mm=0.2)
    assert len(down) < len(points)
    assert down_colors.shape == down.shape

