import cv2
import numpy as np

from specscan.config import CameraModel, StereoRig, default_board
from specscan.geometry import rotation_matrix
from specscan.render import overlay_textured_plane, random_texture, render_board_view
from specscan.session import process_session


def small_rig() -> StereoRig:
    camera = CameraModel(
        K=np.array([[700.0, 0.0, 320.0], [0.0, 700.0, 200.0], [0.0, 0.0, 1.0]]),
        dist=np.zeros(5),
        width=640,
        height=400,
    )
    return StereoRig(
        left=camera,
        right=camera,
        R=np.eye(3),
        T=np.array([-50.0, 0.0, 0.0]),
    )


def test_synthetic_turntable_session(tmp_path):
    rig = small_rig()
    board = default_board()
    texture = random_texture(256, seed=7)
    baseline = rig.baseline_mm
    for index, theta in enumerate((-15.0, 0.0, 15.0)):
        R_board = rotation_matrix(0.0, 0.0, theta)
        t_board = np.array([baseline / 2.0, 0.0, 250.0])
        left_board, _ = render_board_view(
            rig.left, board, R_board, t_board, marker_px=200, board_radius_mm=80.0, seed=index
        )
        right_board, _ = render_board_view(
            rig.right,
            board,
            rig.R @ R_board,
            rig.R @ t_board + rig.T,
            marker_px=200,
            board_radius_mm=80.0,
            seed=index + 1,
        )
        # A 30 mm textured square at board z=-40, i.e. 40 mm in front of the board.
        t_object_left = R_board @ np.array([0.0, 0.0, -40.0]) + t_board
        left = overlay_textured_plane(
            left_board, rig.left, texture, R_board, t_object_left, size_mm=30.0
        )
        t_object_right = rig.R @ t_object_left + rig.T
        right = overlay_textured_plane(
            right_board, rig.right, texture, rig.R @ R_board, t_object_right, size_mm=30.0
        )
        view_dir = tmp_path / f"view_{index:03d}"
        view_dir.mkdir()
        cv2.imwrite(str(view_dir / "background_left.png"), left_board)
        cv2.imwrite(str(view_dir / "background_right.png"), right_board)
        cv2.imwrite(str(view_dir / "left.png"), left)
        cv2.imwrite(str(view_dir / "right.png"), right)

    summary = process_session(
        rig,
        tmp_path,
        tmp_path / "out",
        num_disparities=256,
        block_size=5,
        voxel_mm=1.0,
    )
    assert summary["views_total"] == 3
    assert summary["views_used"] == 3
    for record in summary["per_view"]:
        assert "error" not in record
        assert record["board_reprojection_px"] < 5.0
    assert summary["object_points"] > 100
    dims = summary["measurement"]["oriented_bounding_box"]["dimensions_sorted_mm"]
    assert 20.0 < dims[1] < 40.0
    assert 20.0 < dims[2] < 40.0
    assert dims[0] < 12.0
    cloud = np.asarray(
        [
            [float(v) for v in line.split()[:3]]
            for line in (tmp_path / "out" / "object_cloud.ply").read_text().splitlines()
            if line and line[0] in "-0123456789"
        ]
    )
    assert abs(float(np.median(cloud[:, 2])) + 40.0) < 5.0
    assert 20.0 < float(np.ptp(cloud[:, 0])) < 45.0
    assert 20.0 < float(np.ptp(cloud[:, 1])) < 45.0
