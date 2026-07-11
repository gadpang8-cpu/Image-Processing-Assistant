from __future__ import annotations

from dataclasses import dataclass
import math
from string import Formatter

from PIL import Image, ImageDraw, ImageFont

from app.core.font_utils import load_serif_font
from app.core.image_model import MontageConfig
from app.core.overlay_layout import BBox, draw_rect, measure_text_bbox, place_anchor


SUPPORTED_FIT_MODES = {"contain", "cover", "stretch"}
SUPPORTED_SIZING_MODES = {"fixed_cell", "image_pixels"}
SUPPORTED_IMAGE_POSITIONS = {"center", "top_left", "top_right", "bottom_left", "bottom_right"}
SUPPORTED_LABEL_FORMATS = {"plain_lowercase", "parenthesized_lowercase", "custom"}
CUSTOM_LABEL_TEMPLATE_FIELDS = {"label", "index"}
SUPPORTED_LABEL_POSITIONS = {"top_left", "top_right", "bottom_left", "bottom_right"}


@dataclass(frozen=True)
class MontageLabelLayout:
    text_bbox: tuple[int, int, int, int]
    background_bbox: tuple[int, int, int, int] | None
    anchor_bbox: tuple[int, int, int, int]
    text_draw_xy: tuple[int, int]


@dataclass(frozen=True)
class FittedImageResult:
    image: Image.Image
    bbox_in_cell: tuple[int, int, int, int]


@dataclass(frozen=True)
class MontagePlacement:
    image: Image.Image
    cell_bbox: tuple[int, int, int, int]
    placed_image_bbox: tuple[int, int, int, int]
    panel_index: int
    image_index: int


@dataclass(frozen=True)
class MontageLayout:
    size: tuple[int, int]
    placements: tuple[MontagePlacement, ...]


def create_montage(images: list[Image.Image], config: MontageConfig) -> Image.Image:
    _validate_config(config)
    if not images:
        raise ValueError("Montage requires at least one image.")

    layout = compute_montage_layout(images, config)
    output_width, output_height = layout.size
    montage = Image.new("RGBA", (output_width, output_height), (*config.background_color, 255))

    draw = ImageDraw.Draw(montage)
    font = None
    if config.label_enabled:
        font = load_serif_font(config.label_font_size_px, config.label_font_family, config.label_bold)

    for index, placement in enumerate(layout.placements):
        fitted_image = placement.image
        image_left = placement.placed_image_bbox[0]
        image_top = placement.placed_image_bbox[1]

        if fitted_image.mode == "RGBA":
            montage.paste(fitted_image, (image_left, image_top), fitted_image)
        else:
            montage.paste(fitted_image.convert("RGBA"), (image_left, image_top))

        if config.label_enabled and font is not None:
            label = generate_panel_label(
                placement.panel_index,
                config.label_format,
                config.label_start,
                config.label_custom_template,
            )
            label_layout = compute_label_layout(placement.placed_image_bbox, label, font, config)
            if label_layout.background_bbox is not None:
                draw.rectangle(
                    draw_rect(label_layout.background_bbox),
                    fill=(*config.label_background_color, config.label_background_opacity),
                )
            draw.text(label_layout.text_draw_xy, label, fill=(*config.label_color, 255), font=font)

    return montage.convert("RGB")


def compute_montage_layout(images: list[Image.Image], config: MontageConfig) -> MontageLayout:
    if not images:
        raise ValueError("Montage requires at least one image.")

    panel_items = _resolve_panel_items(images, config)
    if config.sizing_mode == "image_pixels":
        return _compute_image_pixel_layout(panel_items, config)
    return _compute_fixed_cell_layout(panel_items, config)


def calculate_cell_bbox(index: int, config: MontageConfig) -> tuple[int, int, int, int]:
    if index < 0:
        raise ValueError("Montage cell index must be greater than or equal to 0.")
    if config.columns <= 0:
        raise ValueError("Montage columns must be greater than 0.")
    row = index // config.columns
    column = index % config.columns
    left = config.canvas_padding_px + column * (config.cell_width + config.horizontal_spacing_px)
    row_tops = _cumulative_offsets_with_spacings(
        [config.cell_height] * max(config.rows, row + 1),
        _row_spacings(max(config.rows, row + 1), config),
        config.canvas_padding_px,
    )
    top = row_tops[row]
    return (left, top, left + config.cell_width, top + config.cell_height)


def _compute_fixed_cell_layout(
    panel_items: list[tuple[int, int, Image.Image]],
    config: MontageConfig,
) -> MontageLayout:
    output_width = (
        config.columns * config.cell_width
        + (config.columns - 1) * config.horizontal_spacing_px
        + config.canvas_padding_px * 2
    )
    output_height = (
        config.rows * config.cell_height
        + sum(_row_spacings(config.rows, config))
        + config.canvas_padding_px * 2
    )
    placements: list[MontagePlacement] = []
    for panel_index, image_index, image in panel_items:
        cell_bbox = calculate_cell_bbox(panel_index, config)
        cell_x, cell_y, _, _ = cell_bbox
        fitted = fit_image_to_cell(
            image,
            config.cell_width,
            config.cell_height,
            config.fit_mode,
            config.image_position,
        )
        image_left = cell_x + fitted.bbox_in_cell[0]
        image_top = cell_y + fitted.bbox_in_cell[1]
        placed_image_bbox = (
            image_left,
            image_top,
            cell_x + fitted.bbox_in_cell[2],
            cell_y + fitted.bbox_in_cell[3],
        )
        placements.append(MontagePlacement(fitted.image, cell_bbox, placed_image_bbox, panel_index, image_index))
    return MontageLayout((output_width, output_height), tuple(placements))


def _compute_image_pixel_layout(
    panel_items: list[tuple[int, int, Image.Image]],
    config: MontageConfig,
) -> MontageLayout:
    if not panel_items:
        raise ValueError("Montage requires at least one image.")

    used_rows = max(panel_index // config.columns for panel_index, _, _ in panel_items) + 1
    used_columns = max(panel_index % config.columns for panel_index, _, _ in panel_items) + 1
    column_widths = [0] * used_columns
    row_heights = [0] * used_rows

    prepared_items: list[tuple[int, int, Image.Image]] = []
    for panel_index, image_index, source_image in panel_items:
        image = _copy_for_montage(source_image)
        prepared_items.append((panel_index, image_index, image))
        row = panel_index // config.columns
        column = panel_index % config.columns
        column_widths[column] = max(column_widths[column], image.width)
        row_heights[row] = max(row_heights[row], image.height)

    output_width = (
        sum(column_widths)
        + max(0, used_columns - 1) * config.horizontal_spacing_px
        + config.canvas_padding_px * 2
    )
    output_height = (
        sum(row_heights)
        + sum(_row_spacings(used_rows, config))
        + config.canvas_padding_px * 2
    )
    placements: list[MontagePlacement] = []

    column_lefts = _cumulative_offsets(column_widths, config.horizontal_spacing_px, config.canvas_padding_px)
    row_tops = _cumulative_offsets_with_spacings(
        row_heights,
        _row_spacings(used_rows, config),
        config.canvas_padding_px,
    )
    for panel_index, image_index, image in prepared_items:
        row = panel_index // config.columns
        column = panel_index % config.columns
        cell_left = column_lefts[column]
        cell_top = row_tops[row]
        cell_bbox = (
            cell_left,
            cell_top,
            cell_left + column_widths[column],
            cell_top + row_heights[row],
        )
        image_left, image_top = _position_within_box(
            cell_bbox,
            image.width,
            image.height,
            config.image_position,
        )
        placed_image_bbox = (image_left, image_top, image_left + image.width, image_top + image.height)
        placements.append(MontagePlacement(image, cell_bbox, placed_image_bbox, panel_index, image_index))

    return MontageLayout((output_width, output_height), tuple(placements))


def _resolve_panel_items(
    images: list[Image.Image],
    config: MontageConfig,
) -> list[tuple[int, int, Image.Image]]:
    capacity = config.rows * config.columns
    if config.image_order is None:
        if capacity < len(images):
            raise ValueError("Montage grid is too small for the number of images.")
        return [(index, index, image) for index, image in enumerate(images)]

    if len(config.image_order) > capacity:
        raise ValueError("Image order contains more panel positions than the montage grid can hold.")

    seen: set[int] = set()
    panel_items: list[tuple[int, int, Image.Image]] = []
    for panel_index, image_index in enumerate(config.image_order):
        if image_index is None:
            continue
        if image_index < 0 or image_index >= len(images):
            raise ValueError(f"Image order references missing image number {image_index + 1}.")
        if image_index in seen:
            raise ValueError(f"Image order uses image number {image_index + 1} more than once.")
        seen.add(image_index)
        panel_items.append((panel_index, image_index, images[image_index]))

    if not panel_items:
        raise ValueError("Image order does not select any images.")
    return panel_items


def generate_panel_label(
    index: int,
    label_format: str = "plain_lowercase",
    label_start: str = "a",
    label_custom_template: str = "{label}",
) -> str:
    if label_format not in SUPPORTED_LABEL_FORMATS:
        raise ValueError(f"Unsupported montage label format: {label_format}")
    start = _normalize_label_start(label_start)
    label = index_to_lowercase_label(ord(start) - ord("a") + index)
    if label_format == "parenthesized_lowercase":
        return f"({label})"
    if label_format == "custom":
        return _render_custom_panel_label(label_custom_template, label, index + 1)
    return label


def _render_custom_panel_label(template: str, label: str, index: int) -> str:
    template = template.strip() or "{label}"
    try:
        for _, field_name, _, _ in Formatter().parse(template):
            if field_name is None:
                continue
            root = field_name.split(".", 1)[0].split("[", 1)[0]
            if root not in CUSTOM_LABEL_TEMPLATE_FIELDS or root != field_name:
                raise ValueError
        rendered = template.format(label=label, index=index)
    except (KeyError, IndexError, ValueError) as exc:
        raise ValueError("Custom montage label template may only use valid {label} and {index} placeholders.") from exc

    if not rendered.strip():
        raise ValueError("Custom montage label template must render visible text.")
    return rendered


def index_to_lowercase_label(index: int) -> str:
    if index < 0:
        raise ValueError("Panel label index must be greater than or equal to 0.")

    label = ""
    number = index
    while True:
        label = chr(ord("a") + (number % 26)) + label
        number = number // 26 - 1
        if number < 0:
            return label


def compute_label_layout(
    image_bbox: tuple[int, int, int, int],
    label_text: str,
    font: ImageFont.ImageFont,
    config: MontageConfig,
) -> MontageLabelLayout:
    _validate_label_layout_config(config)
    image_left, image_top, image_right, image_bottom = image_bbox
    image_width = image_right - image_left
    image_height = image_bottom - image_top
    if image_width <= 0 or image_height <= 0:
        raise ValueError("Montage image bbox must have positive dimensions.")

    raw_bbox = measure_text_bbox(label_text, font)
    text_width = raw_bbox[2] - raw_bbox[0]
    text_height = raw_bbox[3] - raw_bbox[1]
    if text_width <= 0 or text_height <= 0:
        raise ValueError("Montage label text has no drawable area.")

    if config.label_background:
        anchor_width = text_width + config.label_background_padding_x_px * 2
        anchor_height = text_height + config.label_background_padding_y_px * 2
    else:
        anchor_width = text_width
        anchor_height = text_height

    if anchor_width > image_width or anchor_height > image_height:
        raise ValueError("Montage label layout does not fit inside placed image.")

    anchor = place_anchor(
        BBox(*image_bbox),
        anchor_width,
        anchor_height,
        config.label_position,
        (
            config.label_margin_left_px,
            config.label_margin_right_px,
            config.label_margin_top_px,
            config.label_margin_bottom_px,
        ),
    )
    anchor_left, anchor_top = anchor.left, anchor.top
    anchor_bbox = anchor.as_tuple()

    if config.label_background:
        background_bbox = anchor_bbox
        text_left = anchor_left + config.label_background_padding_x_px
        text_top = anchor_top + config.label_background_padding_y_px
    else:
        background_bbox = None
        text_left = anchor_left
        text_top = anchor_top

    text_bbox = (text_left, text_top, text_left + text_width, text_top + text_height)
    text_draw_xy = (text_left - raw_bbox[0], text_top - raw_bbox[1])
    return MontageLabelLayout(text_bbox=text_bbox, background_bbox=background_bbox, anchor_bbox=anchor_bbox, text_draw_xy=text_draw_xy)


def _validate_config(config: MontageConfig) -> None:
    if config.rows <= 0:
        raise ValueError("Montage rows must be greater than 0.")
    if config.columns <= 0:
        raise ValueError("Montage columns must be greater than 0.")
    if config.cell_width <= 0 or config.cell_height <= 0:
        raise ValueError("Montage cell dimensions must be greater than 0.")
    if config.sizing_mode not in SUPPORTED_SIZING_MODES:
        raise ValueError(f"Unsupported montage sizing mode: {config.sizing_mode}")
    if config.image_position not in SUPPORTED_IMAGE_POSITIONS:
        raise ValueError(f"Unsupported montage image position: {config.image_position}")
    if config.canvas_padding_px < 0:
        raise ValueError("Montage canvas padding must be greater than or equal to 0.")
    if config.horizontal_spacing_px < 0 or config.vertical_spacing_px < 0:
        raise ValueError("Montage spacing must be greater than or equal to 0.")
    if config.middle_vertical_spacing_px is None or config.middle_vertical_spacing_px < 0:
        raise ValueError("Montage middle spacing must be greater than or equal to 0.")
    if config.dpi <= 0:
        raise ValueError("Montage DPI must be greater than 0.")
    if config.fit_mode not in SUPPORTED_FIT_MODES:
        raise ValueError(f"Unsupported fit mode: {config.fit_mode}")
    if config.label_enabled:
        _validate_label_layout_config(config)
        _normalize_label_start(config.label_start)
        if config.label_format not in SUPPORTED_LABEL_FORMATS:
            raise ValueError(f"Unsupported montage label format: {config.label_format}")


def fit_image_to_cell(
    image: Image.Image,
    cell_width: int,
    cell_height: int,
    fit_mode: str,
    image_position: str = "center",
) -> FittedImageResult:
    if cell_width <= 0 or cell_height <= 0:
        raise ValueError("Montage cell dimensions must be greater than 0.")
    if fit_mode not in SUPPORTED_FIT_MODES:
        raise ValueError(f"Unsupported fit mode: {fit_mode}")
    if image_position not in SUPPORTED_IMAGE_POSITIONS:
        raise ValueError(f"Unsupported montage image position: {image_position}")

    source = image.convert("RGBA") if image.mode == "RGBA" else image.convert("RGB")
    resampling = Image.Resampling.LANCZOS

    if fit_mode == "stretch":
        fitted = source.resize((cell_width, cell_height), resampling)
        return FittedImageResult(fitted, (0, 0, cell_width, cell_height))

    if fit_mode == "contain":
        fitted = source.copy()
        fitted.thumbnail((cell_width, cell_height), resampling)
        left, top = _position_within_box((0, 0, cell_width, cell_height), fitted.width, fitted.height, image_position)
        return FittedImageResult(fitted, (left, top, left + fitted.width, top + fitted.height))

    scale = max(cell_width / source.width, cell_height / source.height)
    resized_width = max(1, math.ceil(source.width * scale))
    resized_height = max(1, math.ceil(source.height * scale))
    resized = source.resize((resized_width, resized_height), resampling)
    left = (resized.width - cell_width) // 2
    top = (resized.height - cell_height) // 2
    fitted = resized.crop((left, top, left + cell_width, top + cell_height))
    return FittedImageResult(fitted, (0, 0, cell_width, cell_height))


def _copy_for_montage(image: Image.Image) -> Image.Image:
    return image.copy().convert("RGBA") if image.mode == "RGBA" else image.copy().convert("RGB")


def _cumulative_offsets(sizes: list[int], spacing: int, start: int = 0) -> list[int]:
    offsets: list[int] = []
    current = start
    for size in sizes:
        offsets.append(current)
        current += size + spacing
    return offsets


def _cumulative_offsets_with_spacings(sizes: list[int], spacings: list[int], start: int = 0) -> list[int]:
    offsets: list[int] = []
    current = start
    for index, size in enumerate(sizes):
        offsets.append(current)
        if index < len(spacings):
            current += size + spacings[index]
    return offsets


def _row_spacings(row_count: int, config: MontageConfig) -> list[int]:
    if row_count <= 1:
        return []

    spacings = [config.vertical_spacing_px] * (row_count - 1)
    middle_spacing = config.middle_vertical_spacing_px
    if middle_spacing is None:
        middle_spacing = config.vertical_spacing_px
    upper_group_rows = max(1, row_count // 2)
    middle_gap_index = min(upper_group_rows - 1, row_count - 2)
    spacings[middle_gap_index] = middle_spacing
    return spacings


def _position_within_box(
    box: tuple[int, int, int, int],
    item_width: int,
    item_height: int,
    position: str,
) -> tuple[int, int]:
    left, top, right, bottom = box
    box_width = right - left
    box_height = bottom - top
    if item_width > box_width or item_height > box_height:
        raise ValueError("Item does not fit inside montage box.")

    if position.endswith("right"):
        x = right - item_width
    elif position == "center":
        x = left + (box_width - item_width) // 2
    else:
        x = left

    if position.startswith("bottom"):
        y = bottom - item_height
    elif position == "center":
        y = top + (box_height - item_height) // 2
    else:
        y = top

    return x, y


def _validate_label_layout_config(config: MontageConfig) -> None:
    if config.label_position not in SUPPORTED_LABEL_POSITIONS:
        raise ValueError(f"Unsupported montage label position: {config.label_position}")
    if config.label_font_size_px <= 0:
        raise ValueError("Montage label font size must be greater than 0.")
    if config.label_background_padding_x_px < 0 or config.label_background_padding_y_px < 0:
        raise ValueError("Montage label background padding must be greater than or equal to 0.")
    if not 0 <= config.label_background_opacity <= 255:
        raise ValueError("Montage label background opacity must be between 0 and 255.")
    if min(
        config.label_margin_left_px,
        config.label_margin_right_px,
        config.label_margin_top_px,
        config.label_margin_bottom_px,
    ) < 0:
        raise ValueError("Montage label margins must be greater than or equal to 0.")


def _normalize_label_start(label_start: str) -> str:
    start = label_start.strip().lower()
    if len(start) != 1 or not ("a" <= start <= "z"):
        raise ValueError("Montage label_start must be a letter from a to z.")
    return start
