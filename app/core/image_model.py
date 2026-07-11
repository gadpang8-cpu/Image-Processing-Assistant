from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np


@dataclass
class ImageItem:
    path: str
    name: str
    original_array: np.ndarray
    width: int
    height: int
    dtype: str
    shape: tuple[int, ...]
    file_format: str
    pil_mode: str | None = None
    pixel_size: float | None = None
    pixel_unit: str | None = None


@dataclass(frozen=True)
class MeasurementLine:
    start_x: float
    start_y: float
    end_x: float
    end_y: float

    @property
    def pixel_length(self) -> float:
        return math.hypot(self.end_x - self.start_x, self.end_y - self.start_y)

    @property
    def angle_degrees(self) -> float:
        return math.degrees(math.atan2(self.end_y - self.start_y, self.end_x - self.start_x))


@dataclass
class ScaleBarConfig:
    length_value: float = 20
    length_unit: str = "um"
    calibration_length_value: float = 1.0
    calibration_length_unit: str = "um"
    calibration_pixels: float = 4.0
    # Deprecated compatibility fields. Core scale bar calculation no longer uses these.
    pixel_size: float = 0.25
    pixel_unit: str = "um"
    position: str = "bottom_right"
    color: tuple[int, int, int] = (255, 255, 255)
    thickness_px: int = 4
    font_size_px: int = 18
    margin_px: int = 20
    show_text: bool = True
    background: bool = False
    label_font_family: str = "Times New Roman"
    label_bold: bool = False
    label_position: str = "above"
    label_line_gap_px: int = 6
    background_padding_x_px: int = 8
    background_padding_y_px: int = 6
    background_opacity: int = 160
    margin_left_px: int = 20
    margin_right_px: int = 20
    margin_top_px: int = 20
    margin_bottom_px: int = 20

    def __post_init__(self) -> None:
        if self.margin_px != 20 and (
            self.margin_left_px,
            self.margin_right_px,
            self.margin_top_px,
            self.margin_bottom_px,
        ) == (20, 20, 20, 20):
            self.margin_left_px = self.margin_px
            self.margin_right_px = self.margin_px
            self.margin_top_px = self.margin_px
            self.margin_bottom_px = self.margin_px


@dataclass
class MontageConfig:
    rows: int = 2
    columns: int = 2
    cell_width: int = 512
    cell_height: int = 512
    sizing_mode: str = "fixed_cell"
    image_position: str = "center"
    image_order: tuple[int | None, ...] | None = None
    canvas_padding_px: int = 0
    spacing_px: int = 12
    horizontal_spacing_px: int = 12
    vertical_spacing_px: int = 12
    middle_vertical_spacing_px: int | None = None
    background_color: tuple[int, int, int] = (255, 255, 255)
    fit_mode: str = "contain"
    dpi: int = 300
    use_applied_scale_bars: bool = True
    label_enabled: bool = True
    # Deprecated compatibility field. New code uses label_enabled.
    show_labels: bool | None = None
    label_format: str = "plain_lowercase"
    label_custom_template: str = "{label}"
    label_start: str = "a"
    label_font_family: str = "Times New Roman"
    label_font_size_px: int = 32
    label_bold: bool = False
    label_color: tuple[int, int, int] = (0, 0, 0)
    label_background: bool = False
    label_background_color: tuple[int, int, int] = (255, 255, 255)
    label_background_padding_x_px: int = 8
    label_background_padding_y_px: int = 6
    label_background_opacity: int = 180
    label_position: str = "top_left"
    label_margin_left_px: int = 12
    label_margin_right_px: int = 12
    label_margin_top_px: int = 12
    label_margin_bottom_px: int = 12

    def __post_init__(self) -> None:
        if self.spacing_px != 12 and self.horizontal_spacing_px == 12 and self.vertical_spacing_px == 12:
            self.horizontal_spacing_px = self.spacing_px
            self.vertical_spacing_px = self.spacing_px
        if self.middle_vertical_spacing_px is None:
            self.middle_vertical_spacing_px = self.vertical_spacing_px
        self.spacing_px = self.horizontal_spacing_px
        if self.show_labels is not None:
            self.label_enabled = self.show_labels
        self.show_labels = self.label_enabled


@dataclass
class BatchExportConfig:
    file_format: str = "png"
    name_template: str = "{name}_scale_bar"
    dpi: int = 300


@dataclass
class AppSettings:
    scale_bar: ScaleBarConfig = field(default_factory=ScaleBarConfig)
    montage: MontageConfig = field(default_factory=MontageConfig)
    batch_export: BatchExportConfig = field(default_factory=BatchExportConfig)
