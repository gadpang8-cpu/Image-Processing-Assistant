from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.core.calibration import normalize_unit
from app.core.image_model import BatchExportConfig, ScaleBarConfig


COLOR_OPTIONS: dict[str, tuple[int, int, int]] = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "red": (255, 0, 0),
    "yellow": (255, 255, 0),
}

SUPPORTED_BATCH_FORMATS = {"png", "jpg", "tif"}
DEFAULT_BATCH_TEMPLATE = "{name}_scale_bar"


class ScaleBarPanel(QWidget):
    configChanged = Signal()
    preview_requested = Signal()
    apply_requested = Signal()
    batch_export_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        defaults = ScaleBarConfig()
        batch_defaults = BatchExportConfig()

        self.calibration_length_value_spin = QDoubleSpinBox()
        self.calibration_length_value_spin.setRange(0.000001, 1_000_000_000)
        self.calibration_length_value_spin.setDecimals(6)
        self.calibration_length_value_spin.setValue(defaults.calibration_length_value)

        self.calibration_length_unit_combo = QComboBox()
        self.calibration_length_unit_combo.addItems(["nm", "µm", "um", "mm", "cm"])
        self.calibration_length_unit_combo.setCurrentText("µm")

        self.calibration_pixels_spin = QDoubleSpinBox()
        self.calibration_pixels_spin.setRange(0.000001, 1_000_000_000)
        self.calibration_pixels_spin.setDecimals(6)
        self.calibration_pixels_spin.setSuffix(" px")
        self.calibration_pixels_spin.setValue(defaults.calibration_pixels)

        self.length_input = QDoubleSpinBox()
        self.length_input.setRange(0.000001, 1_000_000)
        self.length_input.setDecimals(6)
        self.length_input.setValue(defaults.length_value)

        self.length_unit_combo = QComboBox()
        self.length_unit_combo.addItems(["nm", "µm", "um", "mm", "cm"])
        self.length_unit_combo.setCurrentText("µm")

        self.position_combo = QComboBox()
        self.position_combo.addItem("左上", "top_left")
        self.position_combo.addItem("右上", "top_right")
        self.position_combo.addItem("左下", "bottom_left")
        self.position_combo.addItem("右下", "bottom_right")
        self.position_combo.setCurrentIndex(self.position_combo.findData(defaults.position))

        self.label_position_combo = QComboBox()
        self.label_position_combo.addItem("数字在上，横线在下", "above")
        self.label_position_combo.addItem("横线在上，数字在下", "below")
        self.label_position_combo.setCurrentIndex(self.label_position_combo.findData(defaults.label_position))

        self.color_combo = QComboBox()
        self.color_combo.addItem("白色", "white")
        self.color_combo.addItem("黑色", "black")
        self.color_combo.addItem("红色", "red")
        self.color_combo.addItem("黄色", "yellow")

        self.thickness_input = QSpinBox()
        self.thickness_input.setRange(1, 200)
        self.thickness_input.setValue(defaults.thickness_px)

        self.font_size_input = QSpinBox()
        self.font_size_input.setRange(1, 300)
        self.font_size_input.setValue(defaults.font_size_px)

        self.label_bold_checkbox = QCheckBox("加粗")
        self.label_bold_checkbox.setChecked(defaults.label_bold)

        self.label_line_gap_input = QSpinBox()
        self.label_line_gap_input.setRange(0, 100)
        self.label_line_gap_input.setValue(defaults.label_line_gap_px)

        self.margin_left_input = QSpinBox()
        self.margin_left_input.setRange(0, 1000)
        self.margin_left_input.setValue(defaults.margin_left_px)

        self.margin_right_input = QSpinBox()
        self.margin_right_input.setRange(0, 1000)
        self.margin_right_input.setValue(defaults.margin_right_px)

        self.margin_top_input = QSpinBox()
        self.margin_top_input.setRange(0, 1000)
        self.margin_top_input.setValue(defaults.margin_top_px)

        self.margin_bottom_input = QSpinBox()
        self.margin_bottom_input.setRange(0, 1000)
        self.margin_bottom_input.setValue(defaults.margin_bottom_px)

        self.background_padding_x_input = QSpinBox()
        self.background_padding_x_input.setRange(0, 200)
        self.background_padding_x_input.setValue(defaults.background_padding_x_px)

        self.background_padding_y_input = QSpinBox()
        self.background_padding_y_input.setRange(0, 200)
        self.background_padding_y_input.setValue(defaults.background_padding_y_px)

        self.background_opacity_input = QSpinBox()
        self.background_opacity_input.setRange(0, 255)
        self.background_opacity_input.setValue(defaults.background_opacity)

        self.show_text_checkbox = QCheckBox()
        self.show_text_checkbox.setChecked(defaults.show_text)

        self.background_checkbox = QCheckBox()
        self.background_checkbox.setChecked(defaults.background)

        self.batch_format_combo = QComboBox()
        self.batch_format_combo.addItem("PNG", "png")
        self.batch_format_combo.addItem("JPEG", "jpg")
        self.batch_format_combo.addItem("TIFF", "tif")
        self.batch_format_combo.setCurrentIndex(self.batch_format_combo.findData(batch_defaults.file_format))

        self.batch_template_input = QLineEdit()
        self.batch_template_input.setText(batch_defaults.name_template)
        self.batch_template_input.setPlaceholderText("{name}_scale_bar，可用 {name} 和 {index}")

        self.batch_dpi_input = QSpinBox()
        self.batch_dpi_input.setRange(1, 2400)
        self.batch_dpi_input.setValue(batch_defaults.dpi)

        preview_button = QPushButton("预览")
        preview_button.clicked.connect(self.preview_requested.emit)

        apply_button = QPushButton("应用到当前图片")
        apply_button.clicked.connect(self.apply_requested.emit)

        batch_export_button = QPushButton("批量导出标尺图")
        batch_export_button.clicked.connect(self.batch_export_requested.emit)

        form = QFormLayout()
        form.addRow("校准长度", self.calibration_length_value_spin)
        form.addRow("校准单位", self.calibration_length_unit_combo)
        form.addRow("对应像素数", self.calibration_pixels_spin)
        form.addRow("标尺长度", self.length_input)
        form.addRow("长度单位", self.length_unit_combo)
        form.addRow("标尺位置", self.position_combo)
        form.addRow("文字/横线位置", self.label_position_combo)
        form.addRow("颜色", self.color_combo)
        form.addRow("线宽(px)", self.thickness_input)
        form.addRow("字体大小(px)", self.font_size_input)
        form.addRow("文字加粗", self.label_bold_checkbox)
        form.addRow("文字-横线间距(px)", self.label_line_gap_input)
        form.addRow("左边距(px)", self.margin_left_input)
        form.addRow("右边距(px)", self.margin_right_input)
        form.addRow("上边距(px)", self.margin_top_input)
        form.addRow("下边距(px)", self.margin_bottom_input)
        form.addRow("背景左右 Padding(px)", self.background_padding_x_input)
        form.addRow("背景上下 Padding(px)", self.background_padding_y_input)
        form.addRow("背景透明度", self.background_opacity_input)
        form.addRow("显示文字", self.show_text_checkbox)
        form.addRow("文字背景", self.background_checkbox)
        form.addRow("批量导出格式", self.batch_format_combo)
        form.addRow("批量文件名模板", self.batch_template_input)
        form.addRow("导出 DPI", self.batch_dpi_input)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(preview_button)
        layout.addWidget(apply_button)
        layout.addWidget(batch_export_button)
        layout.addStretch(1)

        self._connect_change_signals()

    def get_config(self) -> ScaleBarConfig:
        length_value = self.length_input.value()
        calibration_length_value = self.calibration_length_value_spin.value()
        calibration_pixels = self.calibration_pixels_spin.value()
        thickness_px = self.thickness_input.value()
        font_size_px = self.font_size_input.value()
        length_unit = self.length_unit_combo.currentText()
        calibration_length_unit = self.calibration_length_unit_combo.currentText()
        position = self.position_combo.currentData()
        label_position = self.label_position_combo.currentData()
        color_name = self.color_combo.currentData()
        label_line_gap_px = self.label_line_gap_input.value()
        background_padding_x_px = self.background_padding_x_input.value()
        background_padding_y_px = self.background_padding_y_input.value()
        background_opacity = self.background_opacity_input.value()
        margin_left_px = self.margin_left_input.value()
        margin_right_px = self.margin_right_input.value()
        margin_top_px = self.margin_top_input.value()
        margin_bottom_px = self.margin_bottom_input.value()

        if length_value <= 0:
            raise ValueError("Scale length must be greater than 0.")
        if calibration_length_value <= 0:
            raise ValueError("Calibration length must be greater than 0.")
        if calibration_pixels <= 0:
            raise ValueError("Calibration pixels must be greater than 0.")
        if thickness_px <= 0:
            raise ValueError("Thickness must be greater than 0.")
        if font_size_px <= 0:
            raise ValueError("Font size must be greater than 0.")
        normalize_unit(length_unit)
        normalize_unit(calibration_length_unit)
        if position not in {"top_left", "top_right", "bottom_left", "bottom_right"}:
            raise ValueError("Unsupported scale bar position.")
        if label_position not in {"above", "below"}:
            raise ValueError("Unsupported label position.")
        if color_name not in COLOR_OPTIONS:
            raise ValueError("Unsupported scale bar color.")

        return ScaleBarConfig(
            length_value=length_value,
            length_unit=length_unit,
            calibration_length_value=calibration_length_value,
            calibration_length_unit=calibration_length_unit,
            calibration_pixels=calibration_pixels,
            position=position,
            color=COLOR_OPTIONS[color_name],
            thickness_px=thickness_px,
            font_size_px=font_size_px,
            margin_px=min(margin_left_px, margin_right_px, margin_top_px, margin_bottom_px),
            show_text=self.show_text_checkbox.isChecked(),
            background=self.background_checkbox.isChecked(),
            label_font_family="Times New Roman",
            label_bold=self.label_bold_checkbox.isChecked(),
            label_position=label_position,
            label_line_gap_px=label_line_gap_px,
            background_padding_x_px=background_padding_x_px,
            background_padding_y_px=background_padding_y_px,
            background_opacity=background_opacity,
            margin_left_px=margin_left_px,
            margin_right_px=margin_right_px,
            margin_top_px=margin_top_px,
            margin_bottom_px=margin_bottom_px,
        )

    def set_config(self, config: ScaleBarConfig) -> None:
        # Atomic update: suppress per-widget configChanged storms (and the
        # invalid intermediate states they would render), then emit once.
        self.blockSignals(True)
        try:
            self.calibration_length_value_spin.setValue(config.calibration_length_value)
            self._set_combo_text(self.calibration_length_unit_combo, config.calibration_length_unit)
            self.calibration_pixels_spin.setValue(config.calibration_pixels)
            self.length_input.setValue(config.length_value)
            self._set_combo_text(self.length_unit_combo, config.length_unit)
            self._set_combo_data(self.position_combo, config.position)
            self._set_combo_data(self.label_position_combo, config.label_position)
            self._set_combo_data(self.color_combo, self._color_name(config.color))
            self.thickness_input.setValue(config.thickness_px)
            self.font_size_input.setValue(config.font_size_px)
            self.label_bold_checkbox.setChecked(config.label_bold)
            self.label_line_gap_input.setValue(config.label_line_gap_px)
            self.margin_left_input.setValue(config.margin_left_px)
            self.margin_right_input.setValue(config.margin_right_px)
            self.margin_top_input.setValue(config.margin_top_px)
            self.margin_bottom_input.setValue(config.margin_bottom_px)
            self.background_padding_x_input.setValue(config.background_padding_x_px)
            self.background_padding_y_input.setValue(config.background_padding_y_px)
            self.background_opacity_input.setValue(config.background_opacity)
            self.show_text_checkbox.setChecked(config.show_text)
            self.background_checkbox.setChecked(config.background)
        finally:
            self.blockSignals(False)
        self.configChanged.emit()

    def get_batch_export_config(self) -> BatchExportConfig:
        file_format = self.batch_format_combo.currentData()
        name_template = self.batch_template_input.text().strip() or DEFAULT_BATCH_TEMPLATE
        dpi = self.batch_dpi_input.value()
        if file_format not in SUPPORTED_BATCH_FORMATS:
            raise ValueError("Unsupported batch export format.")
        if dpi <= 0:
            raise ValueError("Batch export DPI must be greater than 0.")
        return BatchExportConfig(file_format=file_format, name_template=name_template, dpi=dpi)

    def set_batch_export_config(self, config: BatchExportConfig) -> None:
        self.blockSignals(True)
        try:
            self._set_combo_data(self.batch_format_combo, config.file_format)
            self.batch_template_input.setText(config.name_template or DEFAULT_BATCH_TEMPLATE)
            self.batch_dpi_input.setValue(config.dpi)
        finally:
            self.blockSignals(False)
        self.configChanged.emit()

    def set_calibration(self, calibration_length_value: float, calibration_unit: str, calibration_pixels: float) -> None:
        if calibration_length_value <= 0:
            raise ValueError("Calibration length must be greater than 0.")
        if calibration_pixels <= 0:
            raise ValueError("Calibration pixels must be greater than 0.")
        normalize_unit(calibration_unit)
        self.blockSignals(True)
        try:
            self.calibration_length_value_spin.setValue(calibration_length_value)
            self._set_combo_text(self.calibration_length_unit_combo, calibration_unit)
            self.calibration_pixels_spin.setValue(calibration_pixels)
        finally:
            self.blockSignals(False)
        self.configChanged.emit()

    def config(self) -> ScaleBarConfig:
        return self.get_config()

    def _connect_change_signals(self) -> None:
        emit_changed = lambda *args: self.configChanged.emit()
        self.calibration_length_value_spin.valueChanged.connect(emit_changed)
        self.calibration_length_unit_combo.currentIndexChanged.connect(emit_changed)
        self.calibration_pixels_spin.valueChanged.connect(emit_changed)
        self.length_input.valueChanged.connect(emit_changed)
        self.length_unit_combo.currentIndexChanged.connect(emit_changed)
        self.position_combo.currentIndexChanged.connect(emit_changed)
        self.label_position_combo.currentIndexChanged.connect(emit_changed)
        self.color_combo.currentIndexChanged.connect(emit_changed)
        self.thickness_input.valueChanged.connect(emit_changed)
        self.font_size_input.valueChanged.connect(emit_changed)
        self.label_bold_checkbox.toggled.connect(emit_changed)
        self.label_line_gap_input.valueChanged.connect(emit_changed)
        self.margin_left_input.valueChanged.connect(emit_changed)
        self.margin_right_input.valueChanged.connect(emit_changed)
        self.margin_top_input.valueChanged.connect(emit_changed)
        self.margin_bottom_input.valueChanged.connect(emit_changed)
        self.background_padding_x_input.valueChanged.connect(emit_changed)
        self.background_padding_y_input.valueChanged.connect(emit_changed)
        self.background_opacity_input.valueChanged.connect(emit_changed)
        self.show_text_checkbox.toggled.connect(emit_changed)
        self.background_checkbox.toggled.connect(emit_changed)
        self.batch_format_combo.currentIndexChanged.connect(emit_changed)
        self.batch_template_input.textChanged.connect(emit_changed)
        self.batch_dpi_input.valueChanged.connect(emit_changed)

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    @staticmethod
    def _set_combo_text(combo: QComboBox, value: str) -> None:
        normalized_value = "µm" if normalize_unit(value) == "um" else value
        index = combo.findText(normalized_value)
        if index >= 0:
            combo.setCurrentIndex(index)

    @staticmethod
    def _color_name(color: tuple[int, int, int]) -> str:
        for name, option in COLOR_OPTIONS.items():
            if tuple(color) == option:
                return name
        return "white"
