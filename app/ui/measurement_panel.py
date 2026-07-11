from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.core.calibration import normalize_unit
from app.core.image_model import MeasurementLine


class MeasurementPanel(QWidget):
    calibration_requested = Signal()
    clear_requested = Signal()
    measurement_tool_toggled = Signal(bool)
    line_coordinates_changed = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._updating_coordinates = False

        self.measurement_tool_checkbox = QCheckBox("线段测量")
        self.measurement_tool_checkbox.setChecked(True)
        self.measurement_tool_checkbox.toggled.connect(self.measurement_tool_toggled.emit)

        self.measurement_pixels_label = QLabel("无测量")
        self.measurement_real_length_label = QLabel("无测量")
        self.measurement_angle_label = QLabel("无测量")
        self.measurement_delta_label = QLabel("无测量")

        self.start_x_input = self._coordinate_input()
        self.start_y_input = self._coordinate_input()
        self.end_x_input = self._coordinate_input()
        self.end_y_input = self._coordinate_input()
        self._coordinate_inputs = [
            self.start_x_input,
            self.start_y_input,
            self.end_x_input,
            self.end_y_input,
        ]
        self._set_coordinate_inputs_enabled(False)
        for coordinate_input in self._coordinate_inputs:
            coordinate_input.valueChanged.connect(self._emit_line_coordinates_changed)

        self.known_length_input = QDoubleSpinBox()
        self.known_length_input.setRange(0.000001, 1_000_000_000)
        self.known_length_input.setDecimals(6)
        self.known_length_input.setValue(1.0)

        self.known_unit_combo = QComboBox()
        self.known_unit_combo.addItems(["nm", "µm", "um", "mm", "cm"])
        self.known_unit_combo.setCurrentText("µm")

        set_calibration_button = QPushButton("用当前测量设置校准")
        set_calibration_button.clicked.connect(self.calibration_requested.emit)

        clear_button = QPushButton("清除测量线")
        clear_button.clicked.connect(self.clear_requested.emit)

        form = QFormLayout()
        form.addRow("测量工具", self.measurement_tool_checkbox)
        form.addRow("测量像素", self.measurement_pixels_label)
        form.addRow("测量实际长度", self.measurement_real_length_label)
        form.addRow("角度", self.measurement_angle_label)
        form.addRow("ΔX / ΔY", self.measurement_delta_label)
        form.addRow("X1", self.start_x_input)
        form.addRow("Y1", self.start_y_input)
        form.addRow("X2", self.end_x_input)
        form.addRow("Y2", self.end_y_input)
        form.addRow("已知长度", self.known_length_input)
        form.addRow("已知单位", self.known_unit_combo)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(set_calibration_button)
        layout.addWidget(clear_button)
        layout.addStretch(1)

    def set_measurement_summary(
        self,
        measured_pixels: float | None,
        real_length_text: str | None = None,
        angle_degrees: float | None = None,
        line: MeasurementLine | None = None,
    ) -> None:
        if measured_pixels is None:
            self.measurement_pixels_label.setText("无测量")
            self.measurement_real_length_label.setText("无测量")
            self.measurement_angle_label.setText("无测量")
            self.measurement_delta_label.setText("无测量")
            self._set_line_coordinates(None)
            self._set_coordinate_inputs_enabled(False)
            return

        self.measurement_pixels_label.setText(f"{measured_pixels:.2f} px")
        self.measurement_real_length_label.setText(real_length_text or "未校准")
        if angle_degrees is not None:
            self.measurement_angle_label.setText(f"{angle_degrees:.1f}°")
        else:
            self.measurement_angle_label.setText("无测量")

        if line is not None:
            self.measurement_delta_label.setText(
                f"ΔX {line.end_x - line.start_x:.2f} px，ΔY {line.end_y - line.start_y:.2f} px"
            )
            self._set_coordinate_inputs_enabled(True)
            self._set_line_coordinates(line)
        else:
            self.measurement_delta_label.setText("无测量")
            self._set_coordinate_inputs_enabled(False)

    def get_known_length(self) -> tuple[float, str]:
        value = self.known_length_input.value()
        unit = self.known_unit_combo.currentText()
        if value <= 0:
            raise ValueError("Measurement known length must be greater than 0.")
        normalize_unit(unit)
        return value, unit

    def is_measurement_tool_enabled(self) -> bool:
        return self.measurement_tool_checkbox.isChecked()

    def set_coordinate_bounds(self, width: int | None, height: int | None) -> None:
        max_x = float(width) if width is not None and width > 0 else 1_000_000_000.0
        max_y = float(height) if height is not None and height > 0 else 1_000_000_000.0
        self._updating_coordinates = True
        try:
            self.start_x_input.setRange(0.0, max_x)
            self.end_x_input.setRange(0.0, max_x)
            self.start_y_input.setRange(0.0, max_y)
            self.end_y_input.setRange(0.0, max_y)
        finally:
            self._updating_coordinates = False

    @staticmethod
    def _coordinate_input() -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.0, 1_000_000_000.0)
        spin.setDecimals(3)
        spin.setSingleStep(1.0)
        spin.setSuffix(" px")
        return spin

    def _set_coordinate_inputs_enabled(self, enabled: bool) -> None:
        for coordinate_input in getattr(self, "_coordinate_inputs", []):
            coordinate_input.setEnabled(enabled)

    def _set_line_coordinates(self, line: MeasurementLine | None) -> None:
        self._updating_coordinates = True
        try:
            values = (0.0, 0.0, 0.0, 0.0) if line is None else (
                line.start_x,
                line.start_y,
                line.end_x,
                line.end_y,
            )
            for coordinate_input, value in zip(self._coordinate_inputs, values):
                coordinate_input.setValue(value)
        finally:
            self._updating_coordinates = False

    def _emit_line_coordinates_changed(self, *args: object) -> None:
        if self._updating_coordinates:
            return
        line = MeasurementLine(
            self.start_x_input.value(),
            self.start_y_input.value(),
            self.end_x_input.value(),
            self.end_y_input.value(),
        )
        self.line_coordinates_changed.emit(line)
