from __future__ import annotations

import pytest

from app.core.calibration import (
    calculate_real_length_from_px,
    calculate_scale_bar_px,
    convert_length_to_um,
    format_unit_for_display,
    normalize_unit,
)
from app.core.image_model import MeasurementLine


def test_normalize_micro_units() -> None:
    assert normalize_unit("µm") == "um"
    assert normalize_unit("μm") == "um"
    assert normalize_unit("um") == "um"
    assert normalize_unit("micron") == "um"
    assert normalize_unit("microns") == "um"


def test_format_unit_for_display() -> None:
    assert format_unit_for_display("um") == "µm"
    assert format_unit_for_display("µm") == "µm"
    assert format_unit_for_display("μm") == "µm"
    assert format_unit_for_display("nm") == "nm"
    assert format_unit_for_display("mm") == "mm"
    assert format_unit_for_display("cm") == "cm"


def test_one_um_four_px_calibration() -> None:
    assert calculate_scale_bar_px(50, "um", 1, "um", 4) == 200
    assert calculate_scale_bar_px(20, "µm", 1, "µm", 4) == 80


def test_equivalent_ten_um_forty_px_calibration() -> None:
    assert calculate_scale_bar_px(20, "um", 10, "um", 40) == 80


def test_calculate_real_length_from_measured_pixels() -> None:
    assert calculate_real_length_from_px(80, "um", 10, "um", 40) == 20
    assert calculate_real_length_from_px(2, "nm", 1, "um", 2) == 1000


def test_measurement_line_reports_length_and_angle() -> None:
    line = MeasurementLine(0, 0, 3, 4)

    assert line.pixel_length == 5
    assert round(line.angle_degrees, 2) == 53.13


def test_nm_calibration() -> None:
    assert calculate_scale_bar_px(1, "um", 1000, "nm", 2) == 2


def test_mm_calibration() -> None:
    assert calculate_scale_bar_px(500, "um", 1, "mm", 100) == 50


def test_greek_mu_and_micro_sign_calculate() -> None:
    assert calculate_scale_bar_px(20, "μm", 1, "μm", 4) == 80
    assert calculate_scale_bar_px(20, "µm", 1, "µm", 4) == 80


def test_convert_length_supports_micro_sign() -> None:
    assert convert_length_to_um(5, "µm") == 5


def test_unknown_unit_raises() -> None:
    with pytest.raises(ValueError):
        calculate_scale_bar_px(10, "inch", 1, "um", 4)


def test_invalid_calibration_raises() -> None:
    with pytest.raises(ValueError):
        calculate_scale_bar_px(0, "um", 1, "um", 4)
    with pytest.raises(ValueError):
        calculate_scale_bar_px(10, "um", 0, "um", 4)
    with pytest.raises(ValueError):
        calculate_scale_bar_px(10, "um", 1, "um", 0)


def test_scale_bar_too_small_raises() -> None:
    with pytest.raises(ValueError):
        calculate_scale_bar_px(0.01, "nm", 1, "um", 1)
