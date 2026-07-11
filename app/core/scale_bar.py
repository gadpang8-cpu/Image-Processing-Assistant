from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

from app.core.calibration import calculate_scale_bar_px, format_unit_for_display
from app.core.font_utils import load_serif_font
from app.core.image_model import ScaleBarConfig
from app.core.overlay_layout import BBox, clamp, draw_rect, measure_text_bbox


SUPPORTED_POSITIONS = {"top_left", "top_right", "bottom_left", "bottom_right"}
SUPPORTED_LABEL_POSITIONS = {"above", "below"}


@dataclass(frozen=True)
class ScaleBarLayout:
    line_bbox: BBox
    text_bbox: BBox | None
    element_bbox: BBox
    background_bbox: BBox | None
    text_draw_xy: tuple[int, int] | None


def draw_scale_bar(image: Image.Image, config: ScaleBarConfig) -> Image.Image:
    layout = compute_scale_bar_layout(image.size, config)

    original_mode = image.mode
    output = image.copy().convert("RGBA")
    draw = ImageDraw.Draw(output)

    if config.background and layout.background_bbox is not None:
        draw.rectangle(draw_rect(layout.background_bbox), fill=_background_fill(config.color, config.background_opacity))

    draw.line(
        (
            layout.line_bbox.left,
            _line_center_y(layout.line_bbox),
            layout.line_bbox.right - 1,
            _line_center_y(layout.line_bbox),
        ),
        fill=(*config.color, 255),
        width=config.thickness_px,
    )

    if config.show_text and layout.text_draw_xy is not None:
        font = load_label_font(config.font_size_px, config.label_font_family, config.label_bold)
        text = format_scale_bar_label(config.length_value, config.length_unit)
        draw.text(layout.text_draw_xy, text, fill=(*config.color, 255), font=font)

    if original_mode == "RGBA":
        return output
    return output.convert("RGB")


def compute_scale_bar_layout(image_size: tuple[int, int], config: ScaleBarConfig) -> ScaleBarLayout:
    _validate_config(config)
    image_width, image_height = image_size
    scale_px = calculate_scale_bar_px(
        config.length_value,
        config.length_unit,
        config.calibration_length_value,
        config.calibration_length_unit,
        config.calibration_pixels,
    )
    if scale_px <= 0:
        raise ValueError("Scale bar length rounds to 0 pixels.")
    if scale_px > image_width:
        raise ValueError("Scale bar length exceeds image width.")

    text_metrics = None
    if config.show_text:
        font = load_label_font(config.font_size_px, config.label_font_family, config.label_bold)
        text_metrics = _measure_text(config, font)
    local_line, local_text, local_text_draw_xy, local_element = _build_local_layout(scale_px, config, text_metrics)
    local_background = _background_bbox_for(local_element, config) if config.background else None
    local_outer = local_background if local_background is not None else local_element
    if local_outer.width > image_width or local_outer.height > image_height:
        raise ValueError("Scale bar layout does not fit inside image.")

    normalized_outer, normalized_line, normalized_text, normalized_text_draw_xy, normalized_background = _normalize_local_origin(
        local_outer,
        local_line,
        local_text,
        local_text_draw_xy,
        local_background,
    )
    dx, dy = _placement_offset(image_size, normalized_outer, config)

    return ScaleBarLayout(
        line_bbox=normalized_line.translated(dx, dy),
        text_bbox=normalized_text.translated(dx, dy) if normalized_text is not None else None,
        element_bbox=normalized_outer.translated(dx, dy)
        if not config.background
        else local_element.translated(-local_outer.left + dx, -local_outer.top + dy),
        background_bbox=normalized_background.translated(dx, dy) if normalized_background is not None else None,
        text_draw_xy=(normalized_text_draw_xy[0] + dx, normalized_text_draw_xy[1] + dy)
        if normalized_text_draw_xy is not None
        else None,
    )


def format_scale_bar_label(length_value: float, length_unit: str) -> str:
    return f"{format_number_for_label(length_value)} {format_unit_for_display(length_unit)}"


def format_number_for_label(value: float) -> str:
    numeric = float(value)
    if numeric.is_integer():
        return str(int(numeric))
    return f"{numeric:g}"


def load_label_font(
    font_size_px: int,
    font_family: str = "Times New Roman",
    bold: bool = False,
) -> ImageFont.ImageFont:
    return load_serif_font(font_size_px, font_family, bold)


def _validate_config(config: ScaleBarConfig) -> None:
    if config.position not in SUPPORTED_POSITIONS:
        raise ValueError(f"Unsupported scale bar position: {config.position}")
    if config.label_position not in SUPPORTED_LABEL_POSITIONS:
        raise ValueError(f"Unsupported label position: {config.label_position}")
    if config.thickness_px <= 0:
        raise ValueError("Scale bar thickness must be greater than 0.")
    if config.font_size_px <= 0:
        raise ValueError("Font size must be greater than 0.")
    if config.margin_px < 0:
        raise ValueError("Margin must be greater than or equal to 0.")
    if min(config.margin_left_px, config.margin_right_px, config.margin_top_px, config.margin_bottom_px) < 0:
        raise ValueError("Scale bar margins must be greater than or equal to 0.")
    if config.label_line_gap_px < 0:
        raise ValueError("Label-line gap must be greater than or equal to 0.")
    if config.background_padding_x_px < 0 or config.background_padding_y_px < 0:
        raise ValueError("Background padding must be greater than or equal to 0.")
    if not 0 <= config.background_opacity <= 255:
        raise ValueError("Background opacity must be between 0 and 255.")


def _measure_text(
    config: ScaleBarConfig,
    font: ImageFont.ImageFont,
) -> tuple[int, int, tuple[int, int, int, int]] | None:
    if not config.show_text:
        return None

    text = format_scale_bar_label(config.length_value, config.length_unit)
    bbox = measure_text_bbox(text, font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1], bbox


def _build_local_layout(
    scale_px: int,
    config: ScaleBarConfig,
    text_metrics: tuple[int, int, tuple[int, int, int, int]] | None,
) -> tuple[BBox, BBox | None, tuple[int, int] | None, BBox]:
    if text_metrics is None:
        line = BBox(0, 0, scale_px, config.thickness_px)
        return line, None, None, line

    text_width, text_height, font_bbox = text_metrics
    group_width = max(scale_px, text_width)
    line_left = (group_width - scale_px) // 2
    text_left = (group_width - text_width) // 2

    if config.label_position == "above":
        text_top = 0
        line_top = text_height + config.label_line_gap_px
    else:
        line_top = 0
        text_top = config.thickness_px + config.label_line_gap_px

    line = BBox(line_left, line_top, line_left + scale_px, line_top + config.thickness_px)
    text = BBox(text_left, text_top, text_left + text_width, text_top + text_height)
    text_draw_xy = (text.left - font_bbox[0], text.top - font_bbox[1])
    element = _union_bbox(line, text)
    return line, text, text_draw_xy, element


def _background_bbox_for(element: BBox, config: ScaleBarConfig) -> BBox:
    return BBox(
        element.left - config.background_padding_x_px,
        element.top - config.background_padding_y_px,
        element.right + config.background_padding_x_px,
        element.bottom + config.background_padding_y_px,
    )


def _normalize_local_origin(
    outer: BBox,
    line: BBox,
    text: BBox | None,
    text_draw_xy: tuple[int, int] | None,
    background: BBox | None,
) -> tuple[BBox, BBox, BBox | None, tuple[int, int] | None, BBox | None]:
    dx = -outer.left
    dy = -outer.top
    return (
        outer.translated(dx, dy),
        line.translated(dx, dy),
        text.translated(dx, dy) if text is not None else None,
        (text_draw_xy[0] + dx, text_draw_xy[1] + dy) if text_draw_xy is not None else None,
        background.translated(dx, dy) if background is not None else None,
    )


def _placement_offset(image_size: tuple[int, int], outer: BBox, config: ScaleBarConfig) -> tuple[int, int]:
    image_width, image_height = image_size
    if config.position.endswith("right"):
        x = image_width - config.margin_right_px - outer.width
    else:
        x = config.margin_left_px

    if config.position.startswith("bottom"):
        y = image_height - config.margin_bottom_px - outer.height
    else:
        y = config.margin_top_px

    return (
        clamp(x, 0, image_width - outer.width),
        clamp(y, 0, image_height - outer.height),
    )


def _line_center_y(line: BBox) -> int:
    return line.top + max(0, line.height // 2)


def _union_bbox(first: BBox, second: BBox) -> BBox:
    return BBox(
        min(first.left, second.left),
        min(first.top, second.top),
        max(first.right, second.right),
        max(first.bottom, second.bottom),
    )


def _background_fill(color: tuple[int, int, int], opacity: int) -> tuple[int, int, int, int]:
    average = sum(color) / 3
    if average > 127:
        return (0, 0, 0, opacity)
    return (255, 255, 255, opacity)
