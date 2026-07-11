from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.core.image_model import MontageConfig


COLOR_OPTIONS: dict[str, tuple[int, int, int]] = {
    "black": (0, 0, 0),
    "white": (255, 255, 255),
    "red": (255, 0, 0),
    "yellow": (255, 255, 0),
}

BACKGROUND_COLOR_OPTIONS: dict[str, tuple[int, int, int]] = {
    "white": (255, 255, 255),
    "black": (0, 0, 0),
    "yellow": (255, 255, 0),
}


class MontagePanel(QWidget):
    generate_requested = Signal(MontageConfig)
    configChanged = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        defaults = MontageConfig()

        self.rows_input = QSpinBox()
        self.rows_input.setRange(1, 100)
        self.rows_input.setValue(defaults.rows)

        self.columns_input = QSpinBox()
        self.columns_input.setRange(1, 100)
        self.columns_input.setValue(defaults.columns)

        self.sizing_mode_combo = QComboBox()
        self.sizing_mode_combo.addItem("按图片实际像素", "image_pixels")
        self.sizing_mode_combo.addItem("固定单元尺寸", "fixed_cell")
        self.sizing_mode_combo.setCurrentIndex(self.sizing_mode_combo.findData("image_pixels"))

        self.cell_width_input = QSpinBox()
        self.cell_width_input.setRange(1, 10_000)
        self.cell_width_input.setValue(defaults.cell_width)

        self.cell_height_input = QSpinBox()
        self.cell_height_input.setRange(1, 10_000)
        self.cell_height_input.setValue(defaults.cell_height)

        self.image_position_combo = QComboBox()
        self.image_position_combo.addItem("居中", "center")
        self.image_position_combo.addItem("左上", "top_left")
        self.image_position_combo.addItem("右上", "top_right")
        self.image_position_combo.addItem("左下", "bottom_left")
        self.image_position_combo.addItem("右下", "bottom_right")
        self.image_position_combo.setCurrentIndex(self.image_position_combo.findData(defaults.image_position))

        self.image_order_input = QLineEdit()
        self.image_order_input.setPlaceholderText("例如 3,1,2,4；0 或空项表示空白面板")

        self.canvas_padding_input = QSpinBox()
        self.canvas_padding_input.setRange(0, 5000)
        self.canvas_padding_input.setValue(defaults.canvas_padding_px)

        self.horizontal_spacing_input = QSpinBox()
        self.horizontal_spacing_input.setRange(0, 2000)
        self.horizontal_spacing_input.setValue(defaults.horizontal_spacing_px)

        self.vertical_spacing_input = QSpinBox()
        self.vertical_spacing_input.setRange(0, 2000)
        self.vertical_spacing_input.setValue(defaults.vertical_spacing_px)

        self.middle_vertical_spacing_input = QSpinBox()
        self.middle_vertical_spacing_input.setRange(0, 5000)
        self.middle_vertical_spacing_input.setValue(defaults.middle_vertical_spacing_px or defaults.vertical_spacing_px)

        self.dpi_input = QSpinBox()
        self.dpi_input.setRange(1, 2400)
        self.dpi_input.setValue(defaults.dpi)

        self.use_applied_scale_bars_checkbox = QCheckBox()
        self.use_applied_scale_bars_checkbox.setChecked(defaults.use_applied_scale_bars)

        self.background_combo = QComboBox()
        self.background_combo.addItem("白色", (255, 255, 255))
        self.background_combo.addItem("黑色", (0, 0, 0))

        self.fit_mode_combo = QComboBox()
        self.fit_mode_combo.addItem("完整显示", "contain")
        self.fit_mode_combo.addItem("裁剪填满", "cover")
        self.fit_mode_combo.addItem("拉伸填满", "stretch")
        self.fit_mode_combo.setCurrentIndex(self.fit_mode_combo.findData(defaults.fit_mode))

        self.show_labels_checkbox = QCheckBox()
        self.show_labels_checkbox.setChecked(defaults.label_enabled)

        self.label_format_combo = QComboBox()
        self.label_format_combo.addItem("a, b, c", "plain_lowercase")
        self.label_format_combo.addItem("(a), (b), (c)", "parenthesized_lowercase")
        self.label_format_combo.addItem("自定义", "custom")
        self.label_format_combo.setCurrentIndex(self.label_format_combo.findData(defaults.label_format))

        self.label_custom_template_input = QLineEdit()
        self.label_custom_template_input.setText(defaults.label_custom_template)
        self.label_custom_template_input.setPlaceholderText("{label} 或 {index}；可直接输入 %、-、()，例如 {index}%({label})")

        self.label_font_size_input = QSpinBox()
        self.label_font_size_input.setRange(6, 200)
        self.label_font_size_input.setValue(defaults.label_font_size_px)

        self.label_bold_checkbox = QCheckBox()
        self.label_bold_checkbox.setChecked(defaults.label_bold)

        self.label_color_combo = QComboBox()
        self.label_color_combo.addItem("黑色", "black")
        self.label_color_combo.addItem("白色", "white")
        self.label_color_combo.addItem("红色", "red")
        self.label_color_combo.addItem("黄色", "yellow")

        self.label_background_checkbox = QCheckBox()
        self.label_background_checkbox.setChecked(defaults.label_background)

        self.label_background_color_combo = QComboBox()
        self.label_background_color_combo.addItem("白色", "white")
        self.label_background_color_combo.addItem("黑色", "black")
        self.label_background_color_combo.addItem("黄色", "yellow")

        self.label_background_padding_x_input = QSpinBox()
        self.label_background_padding_x_input.setRange(0, 200)
        self.label_background_padding_x_input.setValue(defaults.label_background_padding_x_px)

        self.label_background_padding_y_input = QSpinBox()
        self.label_background_padding_y_input.setRange(0, 200)
        self.label_background_padding_y_input.setValue(defaults.label_background_padding_y_px)

        self.label_background_opacity_input = QSpinBox()
        self.label_background_opacity_input.setRange(0, 255)
        self.label_background_opacity_input.setValue(defaults.label_background_opacity)

        self.label_position_combo = QComboBox()
        self.label_position_combo.addItem("左上", "top_left")
        self.label_position_combo.addItem("右上", "top_right")
        self.label_position_combo.addItem("左下", "bottom_left")
        self.label_position_combo.addItem("右下", "bottom_right")
        self.label_position_combo.setCurrentIndex(self.label_position_combo.findData(defaults.label_position))

        self.label_margin_left_input = QSpinBox()
        self.label_margin_left_input.setRange(0, 1000)
        self.label_margin_left_input.setValue(defaults.label_margin_left_px)

        self.label_margin_right_input = QSpinBox()
        self.label_margin_right_input.setRange(0, 1000)
        self.label_margin_right_input.setValue(defaults.label_margin_right_px)

        self.label_margin_top_input = QSpinBox()
        self.label_margin_top_input.setRange(0, 1000)
        self.label_margin_top_input.setValue(defaults.label_margin_top_px)

        self.label_margin_bottom_input = QSpinBox()
        self.label_margin_bottom_input.setRange(0, 1000)
        self.label_margin_bottom_input.setValue(defaults.label_margin_bottom_px)

        generate_button = QPushButton("生成拼图")
        generate_button.clicked.connect(self._emit_generate_requested)

        form = QFormLayout()
        form.addRow("行数", self.rows_input)
        form.addRow("列数", self.columns_input)
        form.addRow("尺寸模式", self.sizing_mode_combo)
        form.addRow("单元宽度(px)", self.cell_width_input)
        form.addRow("单元高度(px)", self.cell_height_input)
        self.cell_width_label = form.labelForField(self.cell_width_input)
        self.cell_height_label = form.labelForField(self.cell_height_input)
        form.addRow("图片放置位置", self.image_position_combo)
        form.addRow("图片顺序", self.image_order_input)
        form.addRow("外白边(px)", self.canvas_padding_input)
        form.addRow("水平间距(px)", self.horizontal_spacing_input)
        form.addRow("普通垂直间距(px)", self.vertical_spacing_input)
        form.addRow("上下半区间距(px)", self.middle_vertical_spacing_input)
        form.addRow("DPI", self.dpi_input)
        form.addRow("使用已应用标尺图", self.use_applied_scale_bars_checkbox)
        form.addRow("背景", self.background_combo)
        form.addRow("适配方式", self.fit_mode_combo)
        form.addRow("显示序号", self.show_labels_checkbox)
        form.addRow("序号格式", self.label_format_combo)
        form.addRow("自定义序号模板", self.label_custom_template_input)
        self.label_custom_template_label = form.labelForField(self.label_custom_template_input)
        form.addRow("序号字体大小(px)", self.label_font_size_input)
        form.addRow("序号加粗", self.label_bold_checkbox)
        form.addRow("序号颜色", self.label_color_combo)
        form.addRow("序号背景", self.label_background_checkbox)
        form.addRow("序号背景颜色", self.label_background_color_combo)
        form.addRow("背景左右 Padding(px)", self.label_background_padding_x_input)
        form.addRow("背景上下 Padding(px)", self.label_background_padding_y_input)
        form.addRow("背景透明度", self.label_background_opacity_input)
        form.addRow("序号位置", self.label_position_combo)
        form.addRow("序号左边距(px)", self.label_margin_left_input)
        form.addRow("序号右边距(px)", self.label_margin_right_input)
        form.addRow("序号上边距(px)", self.label_margin_top_input)
        form.addRow("序号下边距(px)", self.label_margin_bottom_input)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(generate_button)
        layout.addStretch(1)

        self.sizing_mode_combo.currentIndexChanged.connect(self._sync_sizing_mode_controls)
        self._sync_sizing_mode_controls()
        self.label_format_combo.currentIndexChanged.connect(self._sync_label_template_controls)
        self._sync_label_template_controls()
        self._connect_config_change_signals()

    def get_config(self, include_image_order: bool = True) -> MontageConfig:
        label_color_name = self.label_color_combo.currentData()
        background_color_name = self.label_background_color_combo.currentData()
        if label_color_name not in COLOR_OPTIONS:
            raise ValueError("Unsupported montage label color.")
        if background_color_name not in BACKGROUND_COLOR_OPTIONS:
            raise ValueError("Unsupported montage label background color.")
        image_order = self._parse_image_order() if include_image_order else None

        return MontageConfig(
            rows=self.rows_input.value(),
            columns=self.columns_input.value(),
            cell_width=self.cell_width_input.value(),
            cell_height=self.cell_height_input.value(),
            sizing_mode=self.sizing_mode_combo.currentData(),
            image_position=self.image_position_combo.currentData(),
            image_order=image_order,
            canvas_padding_px=self.canvas_padding_input.value(),
            horizontal_spacing_px=self.horizontal_spacing_input.value(),
            vertical_spacing_px=self.vertical_spacing_input.value(),
            middle_vertical_spacing_px=self.middle_vertical_spacing_input.value(),
            background_color=self.background_combo.currentData(),
            fit_mode=self.fit_mode_combo.currentData(),
            dpi=self.dpi_input.value(),
            use_applied_scale_bars=self.use_applied_scale_bars_checkbox.isChecked(),
            label_enabled=self.show_labels_checkbox.isChecked(),
            label_format=self.label_format_combo.currentData(),
            label_custom_template=self.label_custom_template_input.text().strip() or "{label}",
            label_start="a",
            label_font_family="Times New Roman",
            label_font_size_px=self.label_font_size_input.value(),
            label_bold=self.label_bold_checkbox.isChecked(),
            label_color=COLOR_OPTIONS[label_color_name],
            label_background=self.label_background_checkbox.isChecked(),
            label_background_color=BACKGROUND_COLOR_OPTIONS[background_color_name],
            label_background_padding_x_px=self.label_background_padding_x_input.value(),
            label_background_padding_y_px=self.label_background_padding_y_input.value(),
            label_background_opacity=self.label_background_opacity_input.value(),
            label_position=self.label_position_combo.currentData(),
            label_margin_left_px=self.label_margin_left_input.value(),
            label_margin_right_px=self.label_margin_right_input.value(),
            label_margin_top_px=self.label_margin_top_input.value(),
            label_margin_bottom_px=self.label_margin_bottom_input.value(),
        )

    def set_config(self, config: MontageConfig) -> None:
        # Atomic update: suppress per-widget configChanged storms (and the
        # invalid intermediate states they would render), then emit once.
        self.blockSignals(True)
        try:
            self._apply_config_to_widgets(config)
        finally:
            self.blockSignals(False)
        self.configChanged.emit()

    def _apply_config_to_widgets(self, config: MontageConfig) -> None:
        self.rows_input.setValue(config.rows)
        self.columns_input.setValue(config.columns)
        self._set_combo_data(self.sizing_mode_combo, config.sizing_mode)
        self.cell_width_input.setValue(config.cell_width)
        self.cell_height_input.setValue(config.cell_height)
        self._set_combo_data(self.image_position_combo, config.image_position)
        self.canvas_padding_input.setValue(config.canvas_padding_px)
        self.horizontal_spacing_input.setValue(config.horizontal_spacing_px)
        self.vertical_spacing_input.setValue(config.vertical_spacing_px)
        middle_spacing = (
            config.middle_vertical_spacing_px
            if config.middle_vertical_spacing_px is not None
            else config.vertical_spacing_px
        )
        self.middle_vertical_spacing_input.setValue(middle_spacing)
        self.dpi_input.setValue(config.dpi)
        self.use_applied_scale_bars_checkbox.setChecked(config.use_applied_scale_bars)
        self._set_combo_data(self.background_combo, tuple(config.background_color))
        self._set_combo_data(self.fit_mode_combo, config.fit_mode)
        self.show_labels_checkbox.setChecked(config.label_enabled)
        self._set_combo_data(self.label_format_combo, config.label_format)
        self.label_custom_template_input.setText(config.label_custom_template or "{label}")
        self._sync_label_template_controls()
        self.label_font_size_input.setValue(config.label_font_size_px)
        self.label_bold_checkbox.setChecked(config.label_bold)
        self._set_combo_data(self.label_color_combo, self._color_name(config.label_color, COLOR_OPTIONS))
        self.label_background_checkbox.setChecked(config.label_background)
        self._set_combo_data(
            self.label_background_color_combo,
            self._color_name(config.label_background_color, BACKGROUND_COLOR_OPTIONS),
        )
        self.label_background_padding_x_input.setValue(config.label_background_padding_x_px)
        self.label_background_padding_y_input.setValue(config.label_background_padding_y_px)
        self.label_background_opacity_input.setValue(config.label_background_opacity)
        self._set_combo_data(self.label_position_combo, config.label_position)
        self.label_margin_left_input.setValue(config.label_margin_left_px)
        self.label_margin_right_input.setValue(config.label_margin_right_px)
        self.label_margin_top_input.setValue(config.label_margin_top_px)
        self.label_margin_bottom_input.setValue(config.label_margin_bottom_px)

    def config(self) -> MontageConfig:
        return self.get_config()

    def _emit_generate_requested(self) -> None:
        try:
            config = self.get_config()
        except Exception as exc:
            QMessageBox.warning(self, "拼图", str(exc))
            return
        self.generate_requested.emit(config)

    def _connect_config_change_signals(self) -> None:
        def emit_changed(*args: object) -> None:
            self.configChanged.emit()

        spin_boxes = (
            self.rows_input,
            self.columns_input,
            self.cell_width_input,
            self.cell_height_input,
            self.canvas_padding_input,
            self.horizontal_spacing_input,
            self.vertical_spacing_input,
            self.middle_vertical_spacing_input,
            self.dpi_input,
            self.label_font_size_input,
            self.label_background_padding_x_input,
            self.label_background_padding_y_input,
            self.label_background_opacity_input,
            self.label_margin_left_input,
            self.label_margin_right_input,
            self.label_margin_top_input,
            self.label_margin_bottom_input,
        )
        for spin_box in spin_boxes:
            spin_box.valueChanged.connect(emit_changed)

        combo_boxes = (
            self.sizing_mode_combo,
            self.image_position_combo,
            self.background_combo,
            self.fit_mode_combo,
            self.label_format_combo,
            self.label_color_combo,
            self.label_background_color_combo,
            self.label_position_combo,
        )
        for combo_box in combo_boxes:
            combo_box.currentIndexChanged.connect(emit_changed)

        checkboxes = (
            self.show_labels_checkbox,
            self.use_applied_scale_bars_checkbox,
            self.label_bold_checkbox,
            self.label_background_checkbox,
        )
        for checkbox in checkboxes:
            checkbox.toggled.connect(emit_changed)

        self.label_custom_template_input.textChanged.connect(emit_changed)

    def _parse_image_order(self) -> tuple[int | None, ...] | None:
        text = self.image_order_input.text().strip()
        if not text:
            return None

        order: list[int | None] = []
        seen: set[int] = set()
        for raw_token in text.split(","):
            token = raw_token.strip()
            if token in {"", "0", "-"}:
                order.append(None)
                continue
            try:
                image_number = int(token)
            except ValueError as exc:
                raise ValueError("图片顺序必须是英文逗号分隔的图片编号，例如 3,1,2,4。") from exc
            if image_number <= 0:
                raise ValueError("图片编号必须大于 0；如需空白位置可使用 0 或留空。")
            image_index = image_number - 1
            if image_index in seen:
                raise ValueError(f"图片编号 {image_number} 被重复使用。")
            seen.add(image_index)
            order.append(image_index)
        return tuple(order)

    def _sync_sizing_mode_controls(self) -> None:
        show_cell_size = self.sizing_mode_combo.currentData() == "fixed_cell"
        self.cell_width_input.setVisible(show_cell_size)
        self.cell_height_input.setVisible(show_cell_size)
        if self.cell_width_label is not None:
            self.cell_width_label.setVisible(show_cell_size)
        if self.cell_height_label is not None:
            self.cell_height_label.setVisible(show_cell_size)

    def _sync_label_template_controls(self) -> None:
        show_custom_template = self.label_format_combo.currentData() == "custom"
        self.label_custom_template_input.setVisible(show_custom_template)
        if self.label_custom_template_label is not None:
            self.label_custom_template_label.setVisible(show_custom_template)

    @staticmethod
    def _set_combo_data(combo: QComboBox, value: object) -> None:
        index = combo.findData(value)
        if index >= 0:
            combo.setCurrentIndex(index)

    @staticmethod
    def _color_name(color: tuple[int, int, int], options: dict[str, tuple[int, int, int]]) -> str:
        for name, option in options.items():
            if tuple(color) == option:
                return name
        return next(iter(options))
