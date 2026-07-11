from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from app.core.font_utils import load_serif_font
from app.core.image_model import MontageConfig
from app.core.montage import (
    calculate_cell_bbox,
    compute_label_layout,
    compute_montage_layout,
    create_montage,
    fit_image_to_cell,
    generate_panel_label,
)


def _image(color: tuple[int, int, int], size: tuple[int, int] = (100, 100)) -> Image.Image:
    return Image.new("RGB", size, color)


def _font():
    return load_serif_font(32, "Times New Roman", False)


def _width(bbox: tuple[int, int, int, int]) -> int:
    return bbox[2] - bbox[0]


def _height(bbox: tuple[int, int, int, int]) -> int:
    return bbox[3] - bbox[1]


def test_generate_panel_label_plain_lowercase() -> None:
    assert generate_panel_label(0, "plain_lowercase") == "a"
    assert generate_panel_label(1, "plain_lowercase") == "b"
    assert generate_panel_label(2, "plain_lowercase") == "c"
    assert generate_panel_label(25, "plain_lowercase") == "z"
    assert generate_panel_label(26, "plain_lowercase") == "aa"
    assert generate_panel_label(27, "plain_lowercase") == "ab"
    assert generate_panel_label(51, "plain_lowercase") == "az"
    assert generate_panel_label(52, "plain_lowercase") == "ba"


def test_generate_panel_label_parenthesized_lowercase() -> None:
    assert generate_panel_label(0, "parenthesized_lowercase") == "(a)"
    assert generate_panel_label(1, "parenthesized_lowercase") == "(b)"
    assert generate_panel_label(2, "parenthesized_lowercase") == "(c)"


def test_generate_panel_label_custom_template() -> None:
    assert generate_panel_label(0, "custom", "a", "{index}. {label}") == "1. a"
    assert generate_panel_label(27, "custom", "a", "Panel {index}: ({label})") == "Panel 28: (ab)"


def test_generate_panel_label_custom_template_supports_literal_symbols() -> None:
    assert generate_panel_label(1, "custom", "a", "{index}% - [{label}]") == "2% - [b]"
    assert generate_panel_label(8, "custom", "a", "{{{label}}} % / + # @ & = _") == "{i} % / + # @ & = _"


def test_generate_panel_label_invalid_inputs_raise() -> None:
    with pytest.raises(ValueError):
        generate_panel_label(0, "uppercase")
    with pytest.raises(ValueError):
        generate_panel_label(0, "plain_lowercase", "1")
    with pytest.raises(ValueError):
        generate_panel_label(0, "custom", "a", "{name}")


def test_montage_config_label_defaults() -> None:
    config = MontageConfig()

    assert config.label_enabled is True
    assert config.sizing_mode == "fixed_cell"
    assert config.image_position == "center"
    assert config.image_order is None
    assert config.canvas_padding_px == 0
    assert config.horizontal_spacing_px == 12
    assert config.vertical_spacing_px == 12
    assert config.middle_vertical_spacing_px == 12
    assert config.dpi == 300
    assert config.use_applied_scale_bars is True
    assert config.label_format == "plain_lowercase"
    assert config.label_custom_template == "{label}"
    assert config.label_start == "a"
    assert config.label_font_family == "Times New Roman"
    assert config.label_font_size_px == 32
    assert config.label_bold is False
    assert config.label_color == (0, 0, 0)
    assert config.label_background is False
    assert config.label_background_padding_x_px == 8
    assert config.label_background_padding_y_px == 6
    assert config.label_position == "top_left"
    assert config.label_margin_left_px == 12
    assert config.label_margin_top_px == 12


def test_spacing_px_compatibility_sets_horizontal_and_vertical_spacing() -> None:
    config = MontageConfig(spacing_px=24)

    assert config.horizontal_spacing_px == 24
    assert config.vertical_spacing_px == 24
    assert config.spacing_px == 24


@pytest.mark.parametrize("bold", [False, True])
def test_load_serif_font_falls_back_without_crashing(bold: bool) -> None:
    font = load_serif_font(32, "Times New Roman", bold)

    assert font is not None


def test_fit_image_to_cell_contain_wide_image_bbox() -> None:
    result = fit_image_to_cell(_image((255, 0, 0), (200, 100)), 200, 200, "contain")

    assert result.image.size == (200, 100)
    assert result.bbox_in_cell == (0, 50, 200, 150)


def test_fit_image_to_cell_contain_tall_image_bbox() -> None:
    result = fit_image_to_cell(_image((255, 0, 0), (100, 200)), 200, 200, "contain")

    assert result.image.size == (100, 200)
    assert result.bbox_in_cell == (50, 0, 150, 200)


def test_fit_image_to_cell_position_can_be_top_left() -> None:
    result = fit_image_to_cell(_image((255, 0, 0), (200, 100)), 200, 200, "contain", "top_left")

    assert result.image.size == (200, 100)
    assert result.bbox_in_cell == (0, 0, 200, 100)


def test_fit_image_to_cell_position_can_be_bottom_right() -> None:
    result = fit_image_to_cell(_image((255, 0, 0), (100, 50)), 200, 200, "contain", "bottom_right")

    assert result.image.size == (100, 50)
    assert result.bbox_in_cell == (100, 150, 200, 200)


@pytest.mark.parametrize("fit_mode", ["cover", "stretch"])
def test_fit_image_to_cell_fill_modes_use_full_cell_bbox(fit_mode: str) -> None:
    result = fit_image_to_cell(_image((255, 0, 0), (200, 100)), 200, 200, fit_mode)

    assert result.image.size == (200, 200)
    assert result.bbox_in_cell == (0, 0, 200, 200)


def test_montage_output_size() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(4)]
    config = MontageConfig(rows=2, columns=2, cell_width=100, cell_height=100, spacing_px=10, show_labels=False)

    result = create_montage(images, config)

    assert result.size == (210, 210)


def test_empty_fixed_cell_montage_raises() -> None:
    with pytest.raises(ValueError, match="at least one image"):
        create_montage([], MontageConfig(label_enabled=False))


def test_montage_output_size_uses_independent_spacing() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(4)]
    config = MontageConfig(
        rows=2,
        columns=2,
        cell_width=100,
        cell_height=100,
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
        label_enabled=False,
    )

    result = create_montage(images, config)

    assert result.size == (210, 230)


def test_montage_output_size_uses_middle_vertical_spacing() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(4)]
    config = MontageConfig(
        rows=2,
        columns=2,
        cell_width=100,
        cell_height=100,
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
        middle_vertical_spacing_px=0,
        label_enabled=False,
    )

    result = create_montage(images, config)
    layout = compute_montage_layout(images, config)

    assert result.size == (210, 200)
    assert layout.placements[2].cell_bbox == (0, 100, 100, 200)


def test_montage_middle_vertical_spacing_applies_between_halves_for_four_rows() -> None:
    images = [_image((index * 20, 0, 0), (50, 50)) for index in range(8)]
    config = MontageConfig(
        rows=4,
        columns=2,
        cell_width=50,
        cell_height=50,
        horizontal_spacing_px=0,
        vertical_spacing_px=10,
        middle_vertical_spacing_px=40,
        label_enabled=False,
    )

    layout = compute_montage_layout(images, config)

    assert layout.size == (100, 260)
    assert layout.placements[0].cell_bbox == (0, 0, 50, 50)
    assert layout.placements[2].cell_bbox == (0, 60, 50, 110)
    assert layout.placements[4].cell_bbox == (0, 150, 50, 200)


def test_fixed_cell_image_order_places_images_in_requested_panels() -> None:
    images = [
        _image((255, 0, 0), (10, 10)),
        _image((0, 255, 0), (10, 10)),
        _image((0, 0, 255), (10, 10)),
    ]
    config = MontageConfig(
        rows=1,
        columns=3,
        cell_width=10,
        cell_height=10,
        horizontal_spacing_px=0,
        vertical_spacing_px=0,
        image_order=(2, 0, 1),
        label_enabled=False,
    )

    result = create_montage(images, config)
    pixels = np.asarray(result)

    np.testing.assert_array_equal(pixels[0, 0], np.array([0, 0, 255], dtype=np.uint8))
    np.testing.assert_array_equal(pixels[0, 10], np.array([255, 0, 0], dtype=np.uint8))
    np.testing.assert_array_equal(pixels[0, 20], np.array([0, 255, 0], dtype=np.uint8))


def test_image_order_can_place_image_in_specific_later_panel() -> None:
    images = [_image((255, 0, 0), (10, 10))]
    config = MontageConfig(
        rows=1,
        columns=3,
        cell_width=10,
        cell_height=10,
        horizontal_spacing_px=0,
        vertical_spacing_px=0,
        image_order=(None, None, 0),
        label_enabled=False,
    )

    layout = compute_montage_layout(images, config)

    assert len(layout.placements) == 1
    assert layout.placements[0].panel_index == 2
    assert layout.placements[0].image_index == 0
    assert layout.placements[0].placed_image_bbox == (20, 0, 30, 10)


def test_image_order_invalid_references_raise() -> None:
    images = [_image((255, 0, 0), (10, 10))]

    with pytest.raises(ValueError):
        create_montage(images, MontageConfig(rows=1, columns=1, image_order=(1,), label_enabled=False))
    with pytest.raises(ValueError):
        create_montage(images, MontageConfig(rows=1, columns=2, image_order=(0, 0), label_enabled=False))
    with pytest.raises(ValueError):
        create_montage(images, MontageConfig(rows=1, columns=1, image_order=(None,), label_enabled=False))


def test_single_row_ignores_vertical_spacing() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(3)]
    config = MontageConfig(
        rows=1,
        columns=3,
        cell_width=100,
        cell_height=100,
        horizontal_spacing_px=10,
        vertical_spacing_px=999,
        label_enabled=False,
    )

    result = create_montage(images, config)

    assert result.size == (320, 100)


def test_single_column_ignores_horizontal_spacing() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(3)]
    config = MontageConfig(
        rows=3,
        columns=1,
        cell_width=100,
        cell_height=100,
        horizontal_spacing_px=999,
        vertical_spacing_px=30,
        label_enabled=False,
    )

    result = create_montage(images, config)

    assert result.size == (100, 360)


def test_calculate_cell_bbox_uses_independent_spacing() -> None:
    config = MontageConfig(
        rows=2,
        columns=2,
        cell_width=100,
        cell_height=100,
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
    )

    assert calculate_cell_bbox(0, config) == (0, 0, 100, 100)
    assert calculate_cell_bbox(1, config) == (110, 0, 210, 100)
    assert calculate_cell_bbox(2, config) == (0, 130, 100, 230)
    assert calculate_cell_bbox(3, config) == (110, 130, 210, 230)


def test_image_pixel_sizing_uses_image_pixels_and_spacing_for_canvas_size() -> None:
    images = [
        _image((255, 0, 0), (100, 50)),
        _image((0, 255, 0), (200, 80)),
        _image((0, 0, 255), (120, 60)),
    ]
    config = MontageConfig(
        rows=2,
        columns=2,
        sizing_mode="image_pixels",
        image_position="top_left",
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
        label_enabled=False,
    )

    result = create_montage(images, config)

    assert result.size == (330, 170)


def test_image_pixel_sizing_layout_uses_actual_image_bboxes() -> None:
    images = [
        _image((255, 0, 0), (100, 50)),
        _image((0, 255, 0), (200, 80)),
        _image((0, 0, 255), (120, 60)),
    ]
    config = MontageConfig(
        rows=2,
        columns=2,
        sizing_mode="image_pixels",
        image_position="top_left",
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
        label_enabled=False,
    )

    layout = compute_montage_layout(images, config)

    assert layout.size == (330, 170)
    assert layout.placements[0].cell_bbox == (0, 0, 120, 80)
    assert layout.placements[0].placed_image_bbox == (0, 0, 100, 50)
    assert layout.placements[1].cell_bbox == (130, 0, 330, 80)
    assert layout.placements[1].placed_image_bbox == (130, 0, 330, 80)
    assert layout.placements[2].cell_bbox == (0, 110, 120, 170)
    assert layout.placements[2].placed_image_bbox == (0, 110, 120, 170)


def test_image_pixel_sizing_can_center_images_inside_row_column_slots() -> None:
    images = [
        _image((255, 0, 0), (100, 50)),
        _image((0, 255, 0), (200, 80)),
        _image((0, 0, 255), (120, 60)),
    ]
    config = MontageConfig(
        rows=2,
        columns=2,
        sizing_mode="image_pixels",
        image_position="center",
        horizontal_spacing_px=10,
        vertical_spacing_px=30,
        label_enabled=False,
    )

    layout = compute_montage_layout(images, config)

    assert layout.placements[0].cell_bbox == (0, 0, 120, 80)
    assert layout.placements[0].placed_image_bbox == (10, 15, 110, 65)


def test_image_pixel_sizing_canvas_padding_adds_outer_white_border() -> None:
    image = _image((255, 0, 0), (100, 50))
    config = MontageConfig(
        rows=1,
        columns=1,
        sizing_mode="image_pixels",
        canvas_padding_px=20,
        background_color=(255, 255, 255),
        label_enabled=False,
    )

    result = create_montage([image], config)
    pixels = np.asarray(result)

    assert result.size == (140, 90)
    np.testing.assert_array_equal(pixels[0, 0], np.array([255, 255, 255], dtype=np.uint8))
    np.testing.assert_array_equal(pixels[20, 20], np.array([255, 0, 0], dtype=np.uint8))


def test_image_pixel_sizing_uses_middle_vertical_spacing() -> None:
    images = [
        _image((255, 0, 0), (100, 50)),
        _image((0, 255, 0), (100, 50)),
        _image((0, 0, 255), (100, 50)),
        _image((255, 255, 0), (100, 50)),
    ]
    config = MontageConfig(
        rows=2,
        columns=2,
        sizing_mode="image_pixels",
        horizontal_spacing_px=0,
        vertical_spacing_px=30,
        middle_vertical_spacing_px=0,
        label_enabled=False,
    )

    layout = compute_montage_layout(images, config)

    assert layout.size == (200, 100)
    assert layout.placements[2].placed_image_bbox == (0, 50, 100, 100)


def test_image_pixel_sizing_canvas_padding_offsets_layout() -> None:
    image = _image((255, 0, 0), (100, 50))
    config = MontageConfig(
        rows=1,
        columns=1,
        sizing_mode="image_pixels",
        canvas_padding_px=20,
        label_enabled=False,
    )

    layout = compute_montage_layout([image], config)

    assert layout.size == (140, 90)
    assert layout.placements[0].cell_bbox == (20, 20, 120, 70)
    assert layout.placements[0].placed_image_bbox == (20, 20, 120, 70)


def test_image_pixel_sizing_does_not_resize_input_images() -> None:
    image = _image((255, 0, 0), (123, 45))
    result = create_montage(
        [image],
        MontageConfig(rows=1, columns=1, sizing_mode="image_pixels", label_enabled=False),
    )

    assert result.size == (123, 45)


def test_three_images_in_two_by_two_grid() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(3)]
    config = MontageConfig(rows=2, columns=2, cell_width=100, cell_height=100, spacing_px=10)

    result = create_montage(images, config)

    assert result.size == (210, 210)


def test_too_many_images_raises() -> None:
    images = [_image((index * 40, 0, 0)) for index in range(5)]
    config = MontageConfig(rows=2, columns=2)

    with pytest.raises(ValueError):
        create_montage(images, config)


@pytest.mark.parametrize("fit_mode", ["contain", "cover", "stretch"])
def test_fit_modes_execute(fit_mode: str) -> None:
    images = [_image((255, 0, 0), (120, 80))]
    config = MontageConfig(rows=1, columns=1, cell_width=100, cell_height=100, fit_mode=fit_mode, show_labels=False)

    result = create_montage(images, config)

    assert result.size == (100, 100)


def test_inputs_are_not_modified() -> None:
    images = [_image((255, 0, 0), (120, 80))]
    before = np.asarray(images[0]).copy()
    config = MontageConfig(rows=1, columns=1, cell_width=100, cell_height=100, fit_mode="cover")

    create_montage(images, config)

    np.testing.assert_array_equal(np.asarray(images[0]), before)


def test_label_background_padding_increases_background_size() -> None:
    font = _font()
    small = compute_label_layout(
        (0, 0, 200, 200),
        "a",
        font,
        MontageConfig(label_background=True, label_background_padding_x_px=2, label_background_padding_y_px=2),
    )
    large = compute_label_layout(
        (0, 0, 200, 200),
        "a",
        font,
        MontageConfig(label_background=True, label_background_padding_x_px=20, label_background_padding_y_px=18),
    )

    assert small.background_bbox is not None
    assert large.background_bbox is not None
    assert _width(large.background_bbox) > _width(small.background_bbox)
    assert _height(large.background_bbox) > _height(small.background_bbox)
    assert large.background_bbox[0] <= large.text_bbox[0]
    assert large.background_bbox[1] <= large.text_bbox[1]
    assert large.background_bbox[2] >= large.text_bbox[2]
    assert large.background_bbox[3] >= large.text_bbox[3]


@pytest.mark.parametrize(
    "bad_config",
    [
        MontageConfig(label_background=True, label_background_padding_x_px=-1),
        MontageConfig(label_background=True, label_background_padding_y_px=-1),
        MontageConfig(label_background=True, label_background_opacity=-1),
        MontageConfig(label_background=True, label_background_opacity=256),
    ],
)
def test_invalid_label_background_settings_raise(bad_config: MontageConfig) -> None:
    with pytest.raises(ValueError):
        compute_label_layout((0, 0, 200, 200), "a", _font(), bad_config)


def test_bottom_right_margins_use_background_bbox_when_background_enabled() -> None:
    layout = compute_label_layout(
        (0, 50, 200, 150),
        "a",
        _font(),
        MontageConfig(
            label_background=True,
            label_position="bottom_right",
            label_margin_right_px=20,
            label_margin_bottom_px=30,
        ),
    )

    assert layout.background_bbox is not None
    assert 200 - layout.background_bbox[2] == 20
    assert 150 - layout.background_bbox[3] == 30


def test_bottom_right_margins_use_text_bbox_without_background() -> None:
    layout = compute_label_layout(
        (0, 50, 200, 150),
        "a",
        _font(),
        MontageConfig(
            label_background=False,
            label_position="bottom_right",
            label_margin_right_px=20,
            label_margin_bottom_px=30,
        ),
    )

    assert layout.background_bbox is None
    assert 200 - layout.text_bbox[2] == 20
    assert 150 - layout.text_bbox[3] == 30


def test_label_layout_top_left_uses_placed_image_bbox_not_cell_origin() -> None:
    layout = compute_label_layout(
        (0, 50, 200, 150),
        "a",
        _font(),
        MontageConfig(
            label_background=False,
            label_position="top_left",
            label_margin_left_px=10,
            label_margin_top_px=10,
        ),
    )

    assert layout.anchor_bbox[0] == 10
    assert layout.anchor_bbox[1] == 60


def test_label_background_margin_uses_placed_image_bbox() -> None:
    layout = compute_label_layout(
        (0, 50, 200, 150),
        "a",
        _font(),
        MontageConfig(
            label_background=True,
            label_position="bottom_right",
            label_margin_right_px=20,
            label_margin_bottom_px=30,
        ),
    )

    assert layout.background_bbox is not None
    assert 200 - layout.background_bbox[2] == 20
    assert 150 - layout.background_bbox[3] == 30


@pytest.mark.parametrize(
    ("position", "expected"),
    [
        ("top_left", ("left", "top")),
        ("top_right", ("right", "top")),
        ("bottom_left", ("left", "bottom")),
        ("bottom_right", ("right", "bottom")),
    ],
)
def test_label_position_uses_placed_image_bbox_margins(position: str, expected: tuple[str, str]) -> None:
    layout = compute_label_layout(
        (20, 30, 220, 180),
        "a",
        _font(),
        MontageConfig(
            label_background=True,
            label_position=position,
            label_margin_left_px=11,
            label_margin_right_px=12,
            label_margin_top_px=13,
            label_margin_bottom_px=14,
        ),
    )
    assert layout.background_bbox is not None
    horizontal, vertical = expected

    if horizontal == "left":
        assert layout.background_bbox[0] - 20 == 11
    else:
        assert 220 - layout.background_bbox[2] == 12

    if vertical == "top":
        assert layout.background_bbox[1] - 30 == 13
    else:
        assert 180 - layout.background_bbox[3] == 14

    assert layout.anchor_bbox[0] >= 20
    assert layout.anchor_bbox[1] >= 30
    assert layout.anchor_bbox[2] <= 220
    assert layout.anchor_bbox[3] <= 180


def test_create_montage_contain_places_label_on_image_not_cell_background() -> None:
    image = _image((255, 0, 0), (200, 100))
    config = MontageConfig(
        rows=1,
        columns=1,
        cell_width=200,
        cell_height=200,
        background_color=(0, 0, 0),
        fit_mode="contain",
        label_background=True,
        label_background_color=(255, 255, 0),
        label_background_padding_x_px=4,
        label_background_padding_y_px=4,
        label_background_opacity=255,
        label_position="top_left",
        label_margin_left_px=10,
        label_margin_top_px=10,
    )

    result = create_montage([image], config)
    pixels = np.asarray(result)

    np.testing.assert_array_equal(pixels[10, 10], np.array([0, 0, 0], dtype=np.uint8))
    np.testing.assert_array_equal(pixels[60, 10], np.array([255, 255, 0], dtype=np.uint8))


@pytest.mark.parametrize("label_format", ["plain_lowercase", "parenthesized_lowercase", "custom"])
def test_create_montage_label_formats_execute(label_format: str) -> None:
    images = [_image((index * 40, 0, 0)) for index in range(4)]
    config = MontageConfig(
        rows=2,
        columns=2,
        cell_width=100,
        cell_height=100,
        label_format=label_format,
        label_custom_template="{index}) {label}",
    )

    result = create_montage(images, config)

    assert result.size == (212, 212)


@pytest.mark.parametrize("label_position", ["top_left", "top_right", "bottom_left", "bottom_right"])
def test_create_montage_label_positions_execute(label_position: str) -> None:
    images = [_image((255, 0, 0))]
    config = MontageConfig(
        rows=1,
        columns=1,
        cell_width=120,
        cell_height=120,
        label_position=label_position,
        label_background=True,
        label_bold=True,
    )

    result = create_montage(images, config)

    assert result.size == (120, 120)
