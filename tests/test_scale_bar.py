from __future__ import annotations

import inspect

import numpy as np
import pytest
from PIL import Image

from app.core import overlay_layout
from app.core.image_model import ScaleBarConfig
from app.core.scale_bar import compute_scale_bar_layout, draw_scale_bar, format_scale_bar_label, load_label_font


def test_scale_bar_config_new_defaults() -> None:
    config = ScaleBarConfig()

    assert config.calibration_length_value == 1.0
    assert config.calibration_length_unit == "um"
    assert config.calibration_pixels == 4.0
    assert config.label_font_family == "Times New Roman"
    assert config.label_bold is False
    assert config.label_position == "above"
    assert config.label_line_gap_px == 6
    assert config.background_padding_x_px == 8
    assert config.background_padding_y_px == 6
    assert config.margin_right_px == 20
    assert config.margin_bottom_px == 20


def test_format_scale_bar_label() -> None:
    assert format_scale_bar_label(20, "um") == "20 µm"
    assert format_scale_bar_label(20.0, "um") == "20 µm"
    assert format_scale_bar_label(12.5, "um") == "12.5 µm"
    assert format_scale_bar_label(1000, "nm") == "1000 nm"


def test_draws_expected_80_px_scale_bar() -> None:
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    config = ScaleBarConfig(
        length_value=20,
        length_unit="um",
        calibration_length_value=1,
        calibration_length_unit="um",
        calibration_pixels=4,
        position="bottom_right",
        color=(255, 255, 255),
        thickness_px=4,
        margin_px=20,
        show_text=False,
    )

    result = draw_scale_bar(image, config)
    pixels = np.asarray(result)

    assert int((pixels[79, :, 0] == 255).sum()) == 80


def test_draw_scale_bar_does_not_modify_original_image() -> None:
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    before = np.asarray(image).copy()

    draw_scale_bar(image, ScaleBarConfig(show_text=False))

    np.testing.assert_array_equal(np.asarray(image), before)


def test_scale_bar_too_long_raises() -> None:
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    config = ScaleBarConfig(length_value=200, length_unit="um")

    with pytest.raises(ValueError):
        draw_scale_bar(image, config)


def test_show_text_false_still_draws() -> None:
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    result = draw_scale_bar(image, ScaleBarConfig(show_text=False))

    assert np.asarray(result).sum() > 0


@pytest.mark.parametrize("unit", ["um", "µm", "μm"])
def test_draw_scale_bar_handles_micro_units(unit: str) -> None:
    image = Image.new("RGB", (120, 100), (0, 0, 0))
    result = draw_scale_bar(
        image,
        ScaleBarConfig(length_value=20, length_unit=unit, show_text=True),
    )

    assert isinstance(result, Image.Image)


@pytest.mark.parametrize("bold", [False, True])
def test_load_times_new_roman_font_falls_back_without_crashing(bold: bool) -> None:
    font = load_label_font(18, "Times New Roman", bold)

    assert font is not None


@pytest.mark.parametrize("bold", [False, True])
def test_draw_scale_bar_handles_bold_label(bold: bool) -> None:
    image = Image.new("RGB", (120, 100), (0, 0, 0))
    result = draw_scale_bar(image, ScaleBarConfig(label_bold=bold))

    assert result.size == image.size


def test_show_text_false_ignores_bold_for_pixels() -> None:
    image = Image.new("RGB", (120, 100), (0, 0, 0))
    regular = draw_scale_bar(image, ScaleBarConfig(show_text=False, label_bold=False))
    bold = draw_scale_bar(image, ScaleBarConfig(show_text=False, label_bold=True))

    np.testing.assert_array_equal(np.asarray(regular), np.asarray(bold))


def test_draw_scale_bar_uses_textbbox_not_textsize() -> None:
    source = inspect.getsource(overlay_layout.measure_text_bbox)

    assert "textbbox" in source
    assert "textsize" not in source


def test_new_calibration_model_sets_line_width() -> None:
    layout = compute_scale_bar_layout(
        (300, 140),
        ScaleBarConfig(
            length_value=50,
            length_unit="um",
            calibration_length_value=1,
            calibration_length_unit="um",
            calibration_pixels=4,
            show_text=False,
        ),
    )

    assert layout.line_bbox.width == 200


@pytest.mark.parametrize("position", ["top_left", "top_right", "bottom_left", "bottom_right"])
def test_all_positions_draw(position: str) -> None:
    image = Image.new("RGB", (100, 100), (0, 0, 0))
    result = draw_scale_bar(
        image,
        ScaleBarConfig(
            length_value=10,
            length_unit="um",
            calibration_length_value=1,
            calibration_length_unit="um",
            calibration_pixels=4,
            position=position,
            show_text=False,
        ),
    )

    assert result.size == image.size


@pytest.mark.parametrize("label_position", ["above", "below"])
def test_label_positions_draw(label_position: str) -> None:
    image = Image.new("RGB", (200, 140), (0, 0, 0))

    result = draw_scale_bar(image, ScaleBarConfig(label_position=label_position))

    assert result.size == image.size


def test_invalid_label_position_raises() -> None:
    image = Image.new("RGB", (200, 140), (0, 0, 0))

    with pytest.raises(ValueError):
        draw_scale_bar(image, ScaleBarConfig(label_position="sideways"))


def test_show_text_false_ignores_label_position_for_pixels() -> None:
    image = Image.new("RGB", (120, 100), (0, 0, 0))
    above = draw_scale_bar(image, ScaleBarConfig(show_text=False, label_position="above"))
    below = draw_scale_bar(image, ScaleBarConfig(show_text=False, label_position="below"))

    np.testing.assert_array_equal(np.asarray(above), np.asarray(below))


def test_layout_text_above_and_below_line() -> None:
    above = compute_scale_bar_layout((300, 200), ScaleBarConfig(label_position="above"))
    below = compute_scale_bar_layout((300, 200), ScaleBarConfig(label_position="below"))

    assert above.text_bbox is not None
    assert below.text_bbox is not None
    assert above.text_bbox.bottom <= above.line_bbox.top
    assert below.text_bbox.top >= below.line_bbox.bottom


def test_background_padding_increases_background_size() -> None:
    small = compute_scale_bar_layout(
        (400, 300),
        ScaleBarConfig(background=True, background_padding_x_px=2, background_padding_y_px=2),
    )
    large = compute_scale_bar_layout(
        (400, 300),
        ScaleBarConfig(background=True, background_padding_x_px=20, background_padding_y_px=16),
    )

    assert small.background_bbox is not None
    assert large.background_bbox is not None
    assert large.background_bbox.width > small.background_bbox.width
    assert large.background_bbox.height > small.background_bbox.height


def test_background_box_wraps_text_line_and_line_only() -> None:
    with_text = compute_scale_bar_layout((400, 300), ScaleBarConfig(background=True))
    line_only = compute_scale_bar_layout((400, 300), ScaleBarConfig(background=True, show_text=False))

    assert with_text.background_bbox is not None
    assert line_only.background_bbox is not None
    assert with_text.background_bbox.left <= with_text.element_bbox.left
    assert with_text.background_bbox.top <= with_text.element_bbox.top
    assert with_text.background_bbox.right >= with_text.element_bbox.right
    assert with_text.background_bbox.bottom >= with_text.element_bbox.bottom
    assert line_only.background_bbox.left <= line_only.line_bbox.left
    assert line_only.background_bbox.top <= line_only.line_bbox.top
    assert line_only.background_bbox.right >= line_only.line_bbox.right
    assert line_only.background_bbox.bottom >= line_only.line_bbox.bottom


@pytest.mark.parametrize(
    "bad_config",
    [
        ScaleBarConfig(background_padding_x_px=-1),
        ScaleBarConfig(background_padding_y_px=-1),
        ScaleBarConfig(label_line_gap_px=-1),
        ScaleBarConfig(background_opacity=-1),
        ScaleBarConfig(background_opacity=256),
    ],
)
def test_invalid_layout_parameters_raise(bad_config: ScaleBarConfig) -> None:
    with pytest.raises(ValueError):
        compute_scale_bar_layout((400, 300), bad_config)


def test_bottom_right_margins_use_background_bbox_when_background_enabled() -> None:
    layout = compute_scale_bar_layout(
        (400, 300),
        ScaleBarConfig(
            position="bottom_right",
            background=True,
            margin_right_px=30,
            margin_bottom_px=40,
        ),
    )

    assert layout.background_bbox is not None
    assert 400 - layout.background_bbox.right == 30
    assert 300 - layout.background_bbox.bottom == 40


def test_bottom_right_margins_use_element_bbox_without_background() -> None:
    layout = compute_scale_bar_layout(
        (400, 300),
        ScaleBarConfig(
            position="bottom_right",
            background=False,
            margin_right_px=30,
            margin_bottom_px=40,
        ),
    )

    assert layout.background_bbox is None
    assert 400 - layout.element_bbox.right == 30
    assert 300 - layout.element_bbox.bottom == 40


@pytest.mark.parametrize(
    ("position", "expected"),
    [
        ("top_left", ("left", "top")),
        ("top_right", ("right", "top")),
        ("bottom_left", ("left", "bottom")),
        ("bottom_right", ("right", "bottom")),
    ],
)
def test_position_uses_directional_margins(position: str, expected: tuple[str, str]) -> None:
    layout = compute_scale_bar_layout(
        (400, 300),
        ScaleBarConfig(
            position=position,
            background=True,
            margin_left_px=11,
            margin_right_px=12,
            margin_top_px=13,
            margin_bottom_px=14,
        ),
    )
    assert layout.background_bbox is not None
    horizontal, vertical = expected

    if horizontal == "left":
        assert layout.background_bbox.left == 11
    else:
        assert 400 - layout.background_bbox.right == 12

    if vertical == "top":
        assert layout.background_bbox.top == 13
    else:
        assert 300 - layout.background_bbox.bottom == 14
