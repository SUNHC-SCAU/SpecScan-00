import numpy as np

from specscan.config import default_board, default_camera, default_rig
from specscan.geometry import rotation_error_deg
from specscan.markers import (
    detect_markers,
    marker_side_lengths,
    relative_pose_from_markers,
    solve_board_pose,
    triangulate_marker_corners,
)
from specscan.render import board_pose_front, render_board_pair, render_board_view


def test_board_pose_from_one_view():
    camera = default_camera()
    board = default_board()
    R_gt, t_gt = board_pose_front(distance_mm=300.0, x_mm=25.0)
    image, _ = render_board_view(camera, board, R_gt, t_gt)
    detections = detect_markers(image, board.dictionary_name, board.marker_ids)
    assert [d.marker_id for d in detections] == list(board.marker_ids)
    R, t, error, ids = solve_board_pose(detections, board, camera)
    assert set(ids) == set(board.marker_ids)
    assert error < 2.0
    assert rotation_error_deg(R, R_gt) < 0.5
    assert np.linalg.norm(t - t_gt) < 1.0


def test_relative_pose_and_scale_from_two_views():
    rig = default_rig()
    board = default_board()
    R_gt, t_gt = board_pose_front(distance_mm=250.0, x_mm=rig.baseline_mm / 2.0)
    pair = render_board_pair(rig, board, R_gt, t_gt)
    left = detect_markers(pair["left"], board.dictionary_name, board.marker_ids)
    right = detect_markers(pair["right"], board.dictionary_name, board.marker_ids)
    assert len(left) == len(right) == 4
    relative = relative_pose_from_markers(
        left, right, rig.left, rig.right, board.marker_size_mm
    )
    assert rotation_error_deg(relative.R, rig.R) < 0.5
    assert np.linalg.norm(relative.T - rig.T) < 1.0
    assert abs(relative.baseline_mm - rig.baseline_mm) < 1.0
    corners = triangulate_marker_corners(left, right, rig, board.marker_size_mm)
    sides = marker_side_lengths(corners)
    for values in sides.values():
        assert np.allclose(values, board.marker_size_mm, atol=0.8)

