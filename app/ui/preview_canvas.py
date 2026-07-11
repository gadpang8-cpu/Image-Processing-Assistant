from __future__ import annotations

import math

from PIL import Image
from PySide6.QtCore import QEvent, QPointF, QRect, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

from app.core.image_model import MeasurementLine


ENDPOINT_HIT_RADIUS_PX = 10.0
MAGNIFIER_SIZE_PX = 88
MAGNIFIER_ZOOM = 4


class PreviewCanvas(QWidget):
    measurementChanged = Signal(object)
    measurementCleared = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._image: Image.Image | None = None
        self._pixmap: QPixmap | None = None
        self._message = "未打开图片"
        self._measurement_line: MeasurementLine | None = None
        self._measurement_enabled = False
        self._dragging_measurement = False
        self._active_endpoint: str | None = None
        self._hover_endpoint: str | None = None

        self._label = QLabel(self._message)
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._label.setWordWrap(True)
        self._label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._label.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._label.setMouseTracking(True)
        self._label.installEventFilter(self)
        self.setMouseTracking(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)

    def set_image(self, image: Image.Image | None) -> None:
        self._image = image.copy() if image is not None else None
        self._pixmap = _pil_to_pixmap(self._image) if self._image is not None else None
        if image is None:
            self._message = "未打开图片"
            self._measurement_line = None
            self._dragging_measurement = False
            self._active_endpoint = None
            self._hover_endpoint = None
        else:
            self._measurement_line = self._clamped_line(self._measurement_line)
        self._update_pixmap()

    def set_message(self, message: str) -> None:
        self._image = None
        self._pixmap = None
        self._measurement_line = None
        self._dragging_measurement = False
        self._active_endpoint = None
        self._hover_endpoint = None
        self._message = message
        self._update_pixmap()

    def measurement_enabled(self) -> bool:
        return self._measurement_enabled

    def set_measurement_enabled(self, enabled: bool) -> None:
        self._measurement_enabled = enabled
        if not enabled:
            self._dragging_measurement = False
            self._hover_endpoint = None
            self._label.unsetCursor()
        else:
            self._label.setCursor(Qt.CursorShape.CrossCursor)
        self._update_pixmap()

    def measurement_line(self) -> MeasurementLine | None:
        return self._measurement_line

    def set_measurement_line(self, line: MeasurementLine | None) -> None:
        self._measurement_line = self._clamped_line(line)
        self._dragging_measurement = False
        if line is None:
            self._active_endpoint = None
            self._hover_endpoint = None
        self._update_pixmap()

    def clear_measurement(self, emit: bool = True) -> None:
        self._measurement_line = None
        self._dragging_measurement = False
        self._active_endpoint = None
        self._hover_endpoint = None
        self._update_pixmap()
        if emit:
            self.measurementCleared.emit()

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        self._update_pixmap()

    def eventFilter(self, watched, event) -> bool:  # noqa: ANN001 - Qt passes QObject/QEvent.
        if watched is not self._label:
            return super().eventFilter(watched, event)

        if event.type() == QEvent.Type.KeyPress:
            if self._handle_key_press(event):
                return True
            return super().eventFilter(watched, event)

        if self._image is None:
            return super().eventFilter(watched, event)

        if not self._measurement_enabled:
            if self._dragging_measurement:
                self._dragging_measurement = False
            return super().eventFilter(watched, event)

        if event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.RightButton:
                self.clear_measurement()
                return True
            if event.button() != Qt.MouseButton.LeftButton:
                return super().eventFilter(watched, event)
            image_point = self._label_point_to_image_xy(self._event_position(event), clamp_outside=False)
            if image_point is None:
                return True
            endpoint = self._nearest_endpoint(self._event_position(event))
            if endpoint is not None and self._measurement_line is not None:
                self._active_endpoint = endpoint
                self._dragging_measurement = True
                self._label.setFocus()
                self._update_pixmap()
                return True
            x, y = image_point
            self._measurement_line = MeasurementLine(x, y, x, y)
            self._dragging_measurement = True
            self._active_endpoint = "end"
            self._hover_endpoint = None
            self._label.setFocus()
            self._update_pixmap()
            self.measurementChanged.emit(self._measurement_line)
            return True

        if event.type() == QEvent.Type.MouseMove and self._dragging_measurement:
            image_point = self._label_point_to_image_xy(self._event_position(event), clamp_outside=True)
            if image_point is None or self._measurement_line is None:
                return True
            x, y = image_point
            self._move_active_endpoint_to(x, y, event.modifiers())
            self._update_pixmap()
            return True

        if event.type() == QEvent.Type.MouseMove:
            self._set_hover_endpoint(self._nearest_endpoint(self._event_position(event)))
            return False

        if event.type() == QEvent.Type.MouseButtonRelease and self._dragging_measurement:
            self._dragging_measurement = False
            image_point = self._label_point_to_image_xy(self._event_position(event), clamp_outside=True)
            if image_point is not None and self._measurement_line is not None:
                x, y = image_point
                self._move_active_endpoint_to(x, y, event.modifiers())
                self._update_pixmap()
            return True

        if event.type() == QEvent.Type.Leave:
            self._set_hover_endpoint(None)
            return False

        return super().eventFilter(watched, event)

    def _update_pixmap(self) -> None:
        if self._pixmap is None:
            self._label.setPixmap(QPixmap())
            self._label.setText(self._message)
            return

        self._label.setText("")
        scaled = self._pixmap.scaled(
            self._label.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self._label.setPixmap(self._pixmap_with_measurement_overlay(scaled))

    def _pixmap_with_measurement_overlay(self, scaled: QPixmap) -> QPixmap:
        if self._measurement_line is None or self._image is None:
            return scaled

        output = QPixmap(scaled)
        painter = QPainter(output)
        try:
            line = self._measurement_line
            start = self._image_point_to_scaled_point(line.start_x, line.start_y, scaled)
            end = self._image_point_to_scaled_point(line.end_x, line.end_y, scaled)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(QPen(QColor(0, 0, 0), 5))
            painter.drawLine(start, end)
            painter.setPen(QPen(QColor(255, 220, 0), 2))
            painter.drawLine(start, end)
            self._draw_endpoint(painter, start, "start")
            self._draw_endpoint(painter, end, "end")
            label = f"{line.pixel_length:.2f} px"
            mid = QPointF((start.x() + end.x()) / 2 + 6, (start.y() + end.y()) / 2 - 6)
            painter.setPen(QPen(QColor(0, 0, 0), 3))
            painter.drawText(mid + QPointF(1, 1), label)
            painter.setPen(QPen(QColor(255, 255, 255), 1))
            painter.drawText(mid, label)
            self._draw_magnifier(painter, output, scaled)
        finally:
            painter.end()
        return output

    def _draw_endpoint(self, painter: QPainter, point: QPointF, endpoint: str) -> None:
        is_active = endpoint == self._active_endpoint
        is_hovered = endpoint == self._hover_endpoint
        radius = 6 if is_active or is_hovered else 4
        color = QColor(0, 190, 255) if is_active else QColor(255, 220, 0)
        if is_hovered and not is_active:
            color = QColor(255, 255, 255)
        painter.setBrush(color)
        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.drawEllipse(point, radius, radius)

    def _draw_magnifier(self, painter: QPainter, output: QPixmap, scaled: QPixmap) -> None:
        if (
            not self._dragging_measurement
            or self._active_endpoint is None
            or self._measurement_line is None
            or self._pixmap is None
        ):
            return

        image_point = self._endpoint_image_point(self._active_endpoint)
        scaled_point = self._image_point_to_scaled_point(image_point.x(), image_point.y(), scaled)
        source_size = max(4, MAGNIFIER_SIZE_PX // MAGNIFIER_ZOOM)
        source_left = int(round(image_point.x() - source_size / 2))
        source_top = int(round(image_point.y() - source_size / 2))
        source_left = min(max(source_left, 0), max(0, self._pixmap.width() - source_size))
        source_top = min(max(source_top, 0), max(0, self._pixmap.height() - source_size))
        source = self._pixmap.copy(QRect(source_left, source_top, source_size, source_size))
        magnified = source.scaled(
            MAGNIFIER_SIZE_PX,
            MAGNIFIER_SIZE_PX,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.FastTransformation,
        )

        target_x = int(round(scaled_point.x() + 14))
        target_y = int(round(scaled_point.y() + 14))
        if target_x + MAGNIFIER_SIZE_PX + 2 > output.width():
            target_x = int(round(scaled_point.x() - MAGNIFIER_SIZE_PX - 14))
        if target_y + MAGNIFIER_SIZE_PX + 2 > output.height():
            target_y = int(round(scaled_point.y() - MAGNIFIER_SIZE_PX - 14))
        target_x = min(max(target_x, 0), max(0, output.width() - MAGNIFIER_SIZE_PX - 2))
        target_y = min(max(target_y, 0), max(0, output.height() - MAGNIFIER_SIZE_PX - 2))

        painter.setPen(QPen(QColor(0, 0, 0), 2))
        painter.setBrush(QColor(255, 255, 255))
        painter.drawRect(target_x, target_y, MAGNIFIER_SIZE_PX + 1, MAGNIFIER_SIZE_PX + 1)
        painter.drawPixmap(target_x + 1, target_y + 1, magnified)
        center_x = target_x + 1 + MAGNIFIER_SIZE_PX // 2
        center_y = target_y + 1 + MAGNIFIER_SIZE_PX // 2
        painter.setPen(QPen(QColor(255, 220, 0), 1))
        painter.drawLine(center_x, target_y + 1, center_x, target_y + MAGNIFIER_SIZE_PX)
        painter.drawLine(target_x + 1, center_y, target_x + MAGNIFIER_SIZE_PX, center_y)

    def _image_point_to_scaled_point(self, image_x: float, image_y: float, scaled: QPixmap) -> QPointF:
        if self._image is None:
            return QPointF()
        return QPointF(
            image_x / self._image.width * scaled.width(),
            image_y / self._image.height * scaled.height(),
        )

    def _endpoint_image_point(self, endpoint: str) -> QPointF:
        if self._measurement_line is None:
            return QPointF()
        if endpoint == "start":
            return QPointF(self._measurement_line.start_x, self._measurement_line.start_y)
        return QPointF(self._measurement_line.end_x, self._measurement_line.end_y)

    def _image_point_to_label_point(self, image_x: float, image_y: float) -> QPointF | None:
        if self._image is None:
            return None
        display_rect = self._display_rect()
        if display_rect is None:
            return None
        left, top, width, height = display_rect
        return QPointF(
            left + image_x / self._image.width * width,
            top + image_y / self._image.height * height,
        )

    def _label_point_to_image_xy(self, point: QPointF, clamp_outside: bool) -> tuple[float, float] | None:
        if self._image is None:
            return None

        display_rect = self._display_rect()
        if display_rect is None:
            return None
        left, top, width, height = display_rect
        local_x = point.x() - left
        local_y = point.y() - top
        if not clamp_outside and not (0 <= local_x <= width and 0 <= local_y <= height):
            return None

        local_x = min(max(local_x, 0.0), float(width))
        local_y = min(max(local_y, 0.0), float(height))
        return (
            local_x / width * self._image.width,
            local_y / height * self._image.height,
        )

    def _nearest_endpoint(self, label_point: QPointF) -> str | None:
        if self._measurement_line is None:
            return None

        nearest_endpoint: str | None = None
        nearest_distance = ENDPOINT_HIT_RADIUS_PX
        for endpoint in ("start", "end"):
            image_point = self._endpoint_image_point(endpoint)
            endpoint_point = self._image_point_to_label_point(image_point.x(), image_point.y())
            if endpoint_point is None:
                continue
            distance = math.hypot(label_point.x() - endpoint_point.x(), label_point.y() - endpoint_point.y())
            if distance <= nearest_distance:
                nearest_endpoint = endpoint
                nearest_distance = distance
        return nearest_endpoint

    def _set_hover_endpoint(self, endpoint: str | None) -> None:
        if endpoint == self._hover_endpoint:
            return
        self._hover_endpoint = endpoint
        if self._measurement_enabled:
            self._label.setCursor(
                Qt.CursorShape.SizeAllCursor if endpoint is not None else Qt.CursorShape.CrossCursor
            )
        self._update_pixmap()

    def _move_active_endpoint_to(self, x: float, y: float, modifiers: Qt.KeyboardModifier) -> None:
        if self._measurement_line is None:
            return

        endpoint = self._active_endpoint or "end"
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            x, y = self._constrained_endpoint_xy(endpoint, x, y)
        x, y = self._clamp_image_xy(x, y)

        if endpoint == "start":
            self._measurement_line = MeasurementLine(
                x,
                y,
                self._measurement_line.end_x,
                self._measurement_line.end_y,
            )
        else:
            self._measurement_line = MeasurementLine(
                self._measurement_line.start_x,
                self._measurement_line.start_y,
                x,
                y,
            )
        self._active_endpoint = endpoint
        self.measurementChanged.emit(self._measurement_line)

    def _constrained_endpoint_xy(self, endpoint: str, x: float, y: float) -> tuple[float, float]:
        if self._measurement_line is None:
            return x, y

        if endpoint == "start":
            anchor_x = self._measurement_line.end_x
            anchor_y = self._measurement_line.end_y
        else:
            anchor_x = self._measurement_line.start_x
            anchor_y = self._measurement_line.start_y

        dx = x - anchor_x
        dy = y - anchor_y
        distance = math.hypot(dx, dy)
        if distance == 0:
            return x, y
        locked_angle = round(math.atan2(dy, dx) / (math.pi / 4)) * (math.pi / 4)
        return anchor_x + math.cos(locked_angle) * distance, anchor_y + math.sin(locked_angle) * distance

    def _handle_key_press(self, event) -> bool:  # noqa: ANN001 - Qt event API differs by version.
        if not self._measurement_enabled or self._image is None or self._measurement_line is None:
            return False

        key = event.key()
        if key not in {
            Qt.Key.Key_Left,
            Qt.Key.Key_Right,
            Qt.Key.Key_Up,
            Qt.Key.Key_Down,
        }:
            return False

        modifiers = event.modifiers()
        step = 10.0 if modifiers & Qt.KeyboardModifier.ShiftModifier else 1.0
        if modifiers & Qt.KeyboardModifier.AltModifier:
            step = 0.1

        dx = 0.0
        dy = 0.0
        if key == Qt.Key.Key_Left:
            dx = -step
        elif key == Qt.Key.Key_Right:
            dx = step
        elif key == Qt.Key.Key_Up:
            dy = -step
        elif key == Qt.Key.Key_Down:
            dy = step

        endpoint = self._active_endpoint or self._hover_endpoint or "end"
        current = self._endpoint_image_point(endpoint)
        self._active_endpoint = endpoint
        self._move_active_endpoint_to(current.x() + dx, current.y() + dy, Qt.KeyboardModifier.NoModifier)
        self._update_pixmap()
        return True

    def _clamped_line(self, line: MeasurementLine | None) -> MeasurementLine | None:
        if line is None or self._image is None:
            return line
        start_x, start_y = self._clamp_image_xy(line.start_x, line.start_y)
        end_x, end_y = self._clamp_image_xy(line.end_x, line.end_y)
        return MeasurementLine(start_x, start_y, end_x, end_y)

    def _clamp_image_xy(self, x: float, y: float) -> tuple[float, float]:
        if self._image is None:
            return x, y
        return (
            min(max(x, 0.0), float(self._image.width)),
            min(max(y, 0.0), float(self._image.height)),
        )

    def _display_rect(self) -> tuple[int, int, int, int] | None:
        if self._image is None:
            return None
        label_width = self._label.width()
        label_height = self._label.height()
        if label_width <= 0 or label_height <= 0:
            return None

        scale = min(label_width / self._image.width, label_height / self._image.height)
        scaled_width = max(1, int(round(self._image.width * scale)))
        scaled_height = max(1, int(round(self._image.height * scale)))
        left = (label_width - scaled_width) // 2
        top = (label_height - scaled_height) // 2
        return left, top, scaled_width, scaled_height

    @staticmethod
    def _event_position(event) -> QPointF:  # noqa: ANN001 - Qt event API differs by version.
        try:
            return event.position()
        except AttributeError:
            return QPointF(event.pos())


def _pil_to_pixmap(image: Image.Image) -> QPixmap:
    rgba = image.convert("RGBA")
    data = rgba.tobytes("raw", "RGBA")
    qimage = QImage(data, rgba.width, rgba.height, QImage.Format.Format_RGBA8888).copy()
    return QPixmap.fromImage(qimage)
