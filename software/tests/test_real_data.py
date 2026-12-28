from pathlib import Path

import pytest

from specscan.tip3d import validate_sample


DATA = Path(__file__).resolve().parents[2] / "data" / "tip3d" / "G-TS-O-HI-7"


@pytest.mark.skipif(not DATA.exists(), reason="TIP3D sample subset not present")
def test_tip3d_marker_scale_and_repeatability():
    result = validate_sample(DATA)
    summary = result["summary"]
    assert summary["n_distributions_valid"] == 3
    assert summary["n_markers_per_distribution"] == 4
    assert 450.0 < summary["baseline_mean_mm"] < 470.0
    assert summary["baseline_std_mm"] < 1.0
    assert 170.0 < summary["relative_rotation_mean_deg"] < 185.0
    assert summary["relative_rotation_std_deg"] < 1.0
    assert summary["max_marker_rotation_deviation_deg"] < 2.0
    assert summary["max_marker_translation_deviation_mm"] < 10.0
    assert 24.9 < summary["marker_edge_mean_mm"] < 25.1
    assert summary["marker_edge_max_abs_error_mm"] < 1.0
    assert summary["max_center_distance_std_mm"] < 0.2
    for distribution in ("single", "multiple", "stacked"):
        item = result["distributions"][distribution]
        assert item["detected_left_ids"] == [5, 6, 7, 8]
        assert item["detected_right_ids"] == [5, 6, 7, 8]

