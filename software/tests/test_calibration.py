from specscan.calibration import synthetic_calibration_benchmark, synthetic_stereo_benchmark


def test_intrinsic_calibration_synthetic():
    result = synthetic_calibration_benchmark(n_views=15)
    assert result["used_views"] >= 12
    assert result["rms_reprojection_px"] < 0.5
    assert result["fx_rel_error_pct"] < 1.0
    assert result["fy_rel_error_pct"] < 1.0


def test_stereo_calibration_synthetic():
    result = synthetic_stereo_benchmark(n_views=15)
    assert result["used_views"] >= 12
    assert result["rms_reprojection_px"] < 0.5
    assert result["rotation_error_deg"] < 0.5
    assert result["translation_error_mm"] < 1.0

