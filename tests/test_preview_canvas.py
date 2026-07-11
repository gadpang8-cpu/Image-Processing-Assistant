from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PIL import Image
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QApplication

from app.core.image_model import MeasurementLine
from app.ui.preview_canvas import PreviewCanvas


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _mouse_event(
    event_type: QEvent.Type,
    x: float,
    y: float,
    button: Qt.MouseButton = Qt.MouseButton.LeftButton,
    buttons: Qt.MouseButton = Qt.MouseButton.LeftButton,
    modifiers: Qt.KeyboardModifier = Qt.KeyboardModifier.NoModifier,
) -> QMouseEvent:
    point = QPointF(x, y)
    return QMouseEvent(event_type, point, point, point, button, buttons, modifiers)


def test_preview_canvas_maps_label_coordinates_to_image_pixels() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(300, 200)
    canvas._label.resize(300, 200)
    canvas.set_image(Image.new("RGB", (100, 100)))

    assert canvas._display_rect() == (50, 0, 200, 200)
    assert canvas._label_point_to_image_xy(QPointF(150, 100), clamp_outside=False) == (50, 50)
    assert canvas._label_point_to_image_xy(QPointF(10, 100), clamp_outside=False) is None
    assert canvas._label_point_to_image_xy(QPointF(10, 100), clamp_outside=True) == (0, 50)


def test_preview_canvas_draws_measurement_overlay_on_scaled_pixmap() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(200, 100)
    canvas._label.resize(200, 100)
    canvas.set_image(Image.new("RGB", (100, 50)))

    canvas.set_measurement_line(MeasurementLine(0, 0, 100, 50))

    assert canvas.measurement_line() is not None
    assert canvas._label.pixmap() is not None
    assert canvas._label.pixmap().size().width() == 200
    assert canvas._label.pixmap().size().height() == 100


def test_preview_canvas_ignores_mouse_measurement_when_disabled() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(200, 100)
    canvas._label.resize(200, 100)
    canvas.set_image(Image.new("RGB", (100, 50)))

    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseButtonPress, 10, 10))
    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseMove, 100, 50, Qt.MouseButton.NoButton))
    canvas.eventFilter(
        canvas._label,
        _mouse_event(
            QEvent.Type.MouseButtonRelease,
            100,
            50,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
        ),
    )

    assert canvas.measurement_line() is None


def test_preview_canvas_draws_measurement_only_when_enabled() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(200, 100)
    canvas._label.resize(200, 100)
    canvas.set_image(Image.new("RGB", (100, 50)))
    canvas.set_measurement_enabled(True)

    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseButtonPress, 10, 10))
    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseMove, 110, 60, Qt.MouseButton.NoButton))
    canvas.eventFilter(
        canvas._label,
        _mouse_event(
            QEvent.Type.MouseButtonRelease,
            110,
            60,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
        ),
    )

    line = canvas.measurement_line()
    assert line is not None
    assert line.start_x == pytest.approx(5)
    assert line.start_y == pytest.approx(5)
    assert line.end_x == pytest.approx(55)
    assert line.end_y == pytest.approx(30)


def test_preview_canvas_drags_existing_endpoint() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(200, 200)
    canvas._label.resize(200, 200)
    canvas.set_image(Image.new("RGB", (100, 100)))
    canvas.set_measurement_line(MeasurementLine(10, 10, 80, 80))
    canvas.set_measurement_enabled(True)

    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseButtonPress, 20, 20))
    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseMove, 40, 20, Qt.MouseButton.NoButton))
    canvas.eventFilter(
        canvas._label,
        _mouse_event(
            QEvent.Type.MouseButtonRelease,
            40,
            20,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
        ),
    )

    line = canvas.measurement_line()
    assert line == MeasurementLine(20, 10, 80, 80)


def test_preview_canvas_shift_drag_locks_measurement_angle() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(100, 100)
    canvas._label.resize(100, 100)
    canvas.set_image(Image.new("RGB", (100, 100)))
    canvas.set_measurement_enabled(True)

    canvas.eventFilter(canvas._label, _mouse_event(QEvent.Type.MouseButtonPress, 10, 10))
    canvas.eventFilter(
        canvas._label,
        _mouse_event(
            QEvent.Type.MouseMove,
            90,
            30,
            Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.ShiftModifier,
        ),
    )

    line = canvas.measurement_line()
    assert line is not None
    assert line.end_y == pytest.approx(line.start_y)


def test_preview_canvas_keyboard_nudges_active_endpoint() -> None:
    _app()
    canvas = PreviewCanvas()
    canvas.resize(100, 100)
    canvas._label.resize(100, 100)
    canvas.set_image(Image.new("RGB", (100, 100)))
    canvas.set_measurement_line(MeasurementLine(0, 0, 10, 10))
    canvas.set_measurement_enabled(True)
    canvas._active_endpoint = "end"

    canvas.eventFilter(
        canvas._label,
        QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Right, Qt.KeyboardModifier.NoModifier),
    )

    line = canvas.measurement_line()
    assert line == MeasurementLine(0, 0, 11, 10)
