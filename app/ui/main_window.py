from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.core.calibration import calculate_real_length_from_px, format_unit_for_display
from app.core.export import export_image
from app.core.image_model import AppSettings, BatchExportConfig, ImageItem, MeasurementLine, MontageConfig
from app.core.montage import create_montage
from app.core.preview_renderer import render_preview_image
from app.core.scale_bar import draw_scale_bar
from app.core.settings import load_app_settings, save_app_settings
from app.core.templates import list_templates, load_template, save_template
from app.io.image_loader import load_image
from app.ui.measurement_panel import MeasurementPanel
from app.ui.montage_panel import MontagePanel
from app.ui.preview_canvas import PreviewCanvas
from app.ui.scale_bar_panel import ScaleBarPanel
from app.ui.template_manager_dialog import TemplateManagerDialog


NO_IMAGE_MESSAGE = "未打开图片"
NO_EXPORT_MESSAGE = "No image available to export."
BATCH_EXPORT_SUFFIXES = {
    "png": ".png",
    "jpg": ".jpg",
    "tif": ".tif",
}
INVALID_FILENAME_CHARS = '<>:"/\\|?*'


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.images: list[ImageItem] = []
        self.annotated_images: dict[int, Image.Image] = {}
        self.measurement_lines: dict[int, MeasurementLine] = {}
        self.current_index: int | None = None
        self.clean_preview_image: Image.Image | None = None
        self.current_preview: Image.Image | None = None
        # current_working_image is a display-derived working image, never raw imported data.
        self.current_working_image: Image.Image | None = None
        self.generated_montage: Image.Image | None = None
        self.scale_bar_preview_enabled = False
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index: int | None = None
        self.current_montage_config: MontageConfig | None = None
        self.current_export_dpi = 300

        self.setWindowTitle("Scientific Image Editor（科研图片编辑器）")
        self.resize(1200, 800)

        self.image_list = QListWidget()
        self.image_list.setMinimumWidth(180)
        self.image_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.image_list.currentRowChanged.connect(self._select_image)

        self.remove_images_button = QPushButton("移除选中图片")
        self.remove_images_button.clicked.connect(self._remove_selected_images)
        self.remove_images_shortcut = QShortcut(QKeySequence.StandardKey.Delete, self.image_list)
        self.remove_images_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.remove_images_shortcut.activated.connect(self._remove_selected_images)

        self.preview_canvas = PreviewCanvas()
        self.measurement_panel = MeasurementPanel()
        self.scale_bar_panel = ScaleBarPanel()
        self.montage_panel = MontagePanel()
        self._load_saved_settings()

        self.scale_bar_panel.preview_requested.connect(self._preview_scale_bar)
        self.scale_bar_panel.apply_requested.connect(self._apply_scale_bar)
        self.scale_bar_panel.batch_export_requested.connect(self._batch_export_scale_bars)
        self.scale_bar_panel.configChanged.connect(self.refresh_scale_bar_preview)
        self.scale_bar_panel.configChanged.connect(self._refresh_measurement_summary)
        self.scale_bar_panel.configChanged.connect(self._persist_current_settings)
        self.measurement_panel.calibration_requested.connect(self._set_calibration_from_measurement)
        self.measurement_panel.clear_requested.connect(self._clear_measurement)
        self.measurement_panel.line_coordinates_changed.connect(self._set_measurement_line_from_panel)
        self.preview_canvas.measurementChanged.connect(self._on_measurement_changed)
        self.preview_canvas.measurementCleared.connect(self._on_measurement_cleared)

        self.montage_panel.generate_requested.connect(self._generate_montage)
        self.montage_panel.configChanged.connect(self.refresh_montage_preview)
        self.montage_panel.configChanged.connect(self._persist_current_settings)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._scrollable_panel(self.measurement_panel), "测量")
        self.tabs.addTab(self._scrollable_panel(self.scale_bar_panel), "标尺")
        self.tabs.addTab(self._scrollable_panel(self.montage_panel), "拼图")
        self.tabs.setMinimumWidth(300)
        self.tabs.currentChanged.connect(self._sync_measurement_interaction)
        self.measurement_panel.measurement_tool_toggled.connect(self._sync_measurement_interaction)
        self._sync_measurement_interaction()

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.addWidget(self._image_list_panel(), 1)
        layout.addWidget(self.preview_canvas, 5)
        layout.addWidget(self.tabs, 2)
        self.setCentralWidget(central)

        self._create_menu()

    def _create_menu(self) -> None:
        file_menu = self.menuBar().addMenu("文件")

        open_action = file_menu.addAction("打开图片")
        open_action.triggered.connect(self._open_images)

        reload_preview_action = file_menu.addAction("重载预览 / Reload Preview")
        reload_preview_action.triggered.connect(self._display_preview)

        export_action = file_menu.addAction("导出当前图像")
        export_action.triggered.connect(self._export_current)

        file_menu.addSeparator()

        exit_action = file_menu.addAction("退出")
        exit_action.triggered.connect(self.close)

        self._create_template_menu()

    def _create_template_menu(self) -> None:
        self.template_menu = self.menuBar().addMenu("模板")

        save_template_action = self.template_menu.addAction("保存当前为模板…")
        save_template_action.triggered.connect(self._save_current_as_template)

        self.apply_template_menu = self.template_menu.addMenu("应用模板")

        self.template_menu.addSeparator()

        manage_templates_action = self.template_menu.addAction("管理模板…")
        manage_templates_action.triggered.connect(self._manage_templates)

        self.template_menu.aboutToShow.connect(self._refresh_apply_template_menu)
        self._refresh_apply_template_menu()

    def _refresh_apply_template_menu(self) -> None:
        self.apply_template_menu.clear()
        names = list_templates()
        if not names:
            empty_action = self.apply_template_menu.addAction("（暂无模板）")
            empty_action.setEnabled(False)
            return
        for name in names:
            action = self.apply_template_menu.addAction(name)
            action.triggered.connect(
                lambda checked=False, template_name=name: self._apply_template(template_name)
            )

    def _current_app_settings(self) -> AppSettings:
        return AppSettings(
            scale_bar=self.scale_bar_panel.get_config(),
            montage=self.montage_panel.get_config(include_image_order=False),
            batch_export=self.scale_bar_panel.get_batch_export_config(),
        )

    def _save_current_as_template(self) -> None:
        name, ok = QInputDialog.getText(self, "保存模板", "模板名称：")
        if not ok:
            return
        name = name.strip()
        if not name:
            QMessageBox.warning(self, "保存模板", "模板名称不能为空。")
            return
        if name in list_templates():
            reply = QMessageBox.question(
                self, "保存模板", f"模板“{name}”已存在，是否覆盖？"
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        try:
            save_template(name, self._current_app_settings())
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "保存模板", f"保存失败：{exc}")
            return
        QMessageBox.information(self, "保存模板", f"已保存模板“{name}”。")

    def _apply_template(self, name: str) -> None:
        settings = load_template(name)
        if settings is None:
            QMessageBox.warning(self, "应用模板", f"无法加载模板“{name}”。")
            return
        self.scale_bar_panel.set_config(settings.scale_bar)
        self.scale_bar_panel.set_batch_export_config(settings.batch_export)
        self.montage_panel.set_config(settings.montage)
        self._persist_current_settings()
        QMessageBox.information(self, "应用模板", f"已应用模板“{name}”。")

    def _manage_templates(self) -> None:
        dialog = TemplateManagerDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.applied_template:
            self._apply_template(dialog.applied_template)

    def _open_images(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "打开图片",
            "",
            "图片 (*.png *.jpg *.jpeg *.tif *.tiff)",
        )
        if not paths:
            return

        first_new_index = len(self.images)
        loaded_count = 0
        errors: list[str] = []
        for path in paths:
            try:
                item = load_image(path)
                self.images.append(item)
                self.image_list.addItem(item.name)
                loaded_count += 1
            except Exception as exc:
                errors.append(f"{Path(path).name}: {exc}")

        if loaded_count:
            self.image_list.blockSignals(True)
            self.image_list.setCurrentRow(first_new_index)
            self.image_list.blockSignals(False)
            self.select_image(first_new_index, render=True)

        if errors:
            QMessageBox.warning(self, "打开图片", "\n".join(errors))

    def _remove_selected_images(self) -> None:
        rows = self._selected_image_rows()
        if not rows:
            return
        self._remove_image_rows(rows)

    def _selected_image_rows(self) -> list[int]:
        selected_rows = {
            index.row()
            for index in self.image_list.selectedIndexes()
            if 0 <= index.row() < len(self.images)
        }
        current_row = self.image_list.currentRow()
        if not selected_rows and 0 <= current_row < len(self.images):
            selected_rows.add(current_row)
        return sorted(selected_rows)

    def _remove_image_rows(self, rows: list[int]) -> None:
        if not rows:
            return

        remove_rows = {row for row in rows if 0 <= row < len(self.images)}
        if not remove_rows:
            return

        old_count = len(self.images)
        kept_old_indices = [index for index in range(old_count) if index not in remove_rows]
        old_to_new_index = {old_index: new_index for new_index, old_index in enumerate(kept_old_indices)}
        next_index = self._next_index_after_removal(remove_rows, old_to_new_index)

        self.images = [self.images[index] for index in kept_old_indices]
        self.annotated_images = {
            old_to_new_index[old_index]: image
            for old_index, image in self.annotated_images.items()
            if old_index in old_to_new_index
        }
        self.measurement_lines = {
            old_to_new_index[old_index]: line
            for old_index, line in self.measurement_lines.items()
            if old_index in old_to_new_index
        }

        self.image_list.blockSignals(True)
        try:
            for row in sorted(remove_rows, reverse=True):
                self.image_list.takeItem(row)
            self.image_list.clearSelection()
            self.image_list.setCurrentRow(next_index if next_index is not None else -1)
        finally:
            self.image_list.blockSignals(False)

        if next_index is None:
            self._clear_current_image_state(NO_IMAGE_MESSAGE)
            return

        self.select_image(next_index, render=True)

    def _next_index_after_removal(
        self,
        remove_rows: set[int],
        old_to_new_index: dict[int, int],
    ) -> int | None:
        if not old_to_new_index:
            return None

        if self.current_index is not None and self.current_index in old_to_new_index:
            return old_to_new_index[self.current_index]

        first_removed_row = min(remove_rows)
        return min(first_removed_row, len(old_to_new_index) - 1)

    def _select_image(self, row: int) -> None:
        if row < 0 or row >= len(self.images):
            self._clear_current_image_state(NO_IMAGE_MESSAGE if not self.images else "")
            return

        self.select_image(row, render=True)

    def select_image(self, index: int, render: bool = True) -> None:
        if index < 0 or index >= len(self.images):
            raise IndexError(f"Image index out of range: {index}")

        self.current_index = index
        self.clean_preview_image = None
        self.current_preview = None
        self.current_working_image = None
        self.generated_montage = None
        self.scale_bar_preview_enabled = False
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index = None
        self.current_montage_config = None
        self.current_export_dpi = 300

        if render:
            self.render_current_image_preview()
        else:
            self.preview_canvas.set_message("已选择图片。")

    def render_current_image_preview(self, use_cached_annotation: bool = True) -> Image.Image:
        item = self._current_image_item()
        if item is None:
            raise ValueError("No image is selected.")

        preview = render_preview_image(item)
        self.clean_preview_image = preview
        if (
            use_cached_annotation
            and self.current_index is not None
            and self.current_index in self.annotated_images
        ):
            working = self.annotated_images[self.current_index].copy()
        else:
            working = preview.copy()
        self.current_preview = working.copy()
        self.current_working_image = working.copy()
        self.generated_montage = None
        self.scale_bar_preview_enabled = False
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index = None
        self.current_montage_config = None
        self.current_export_dpi = 300
        self.preview_canvas.set_image(self.current_preview)
        self.measurement_panel.set_coordinate_bounds(self.current_preview.width, self.current_preview.height)
        self._restore_current_measurement_line()
        return preview

    def reset_current_preview_from_image(self) -> None:
        if self.current_index is not None:
            self.annotated_images.pop(self.current_index, None)
        self.render_current_image_preview(use_cached_annotation=False)

    def _display_preview(self) -> None:
        if self._current_image_item() is None:
            QMessageBox.information(self, "重载预览", "请先在左侧选择一张图片。")
            return

        try:
            self.reset_current_preview_from_image()
        except Exception as exc:
            QMessageBox.warning(self, "重载预览", str(exc))

    def _preview_scale_bar(self) -> None:
        if not self._ensure_clean_preview_image():
            QMessageBox.information(self, "标尺", "请先打开或选择一张图片。")
            return

        self.scale_bar_preview_enabled = True
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index = None
        self.refresh_scale_bar_preview()

    def _apply_scale_bar(self) -> None:
        if not self._ensure_clean_preview_image():
            QMessageBox.information(self, "标尺", "请先打开或选择一张图片。")
            return

        self.scale_bar_preview_enabled = True
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index = self.current_index
        self.refresh_scale_bar_preview()

    def refresh_scale_bar_preview(self) -> None:
        if not self.scale_bar_preview_enabled:
            return
        if self.clean_preview_image is None:
            return

        try:
            config = self.scale_bar_panel.get_config()
            annotated = draw_scale_bar(self.clean_preview_image.copy(), config)
            self.current_working_image = annotated
            self.current_preview = annotated.copy()
            if (
                self.scale_bar_apply_target_index is not None
                and self.scale_bar_apply_target_index == self.current_index
            ):
                self.annotated_images[self.scale_bar_apply_target_index] = annotated.copy()
            self.preview_canvas.set_image(self.current_preview)
            self.measurement_panel.set_coordinate_bounds(self.current_preview.width, self.current_preview.height)
        except Exception as exc:
            QMessageBox.warning(self, "标尺", str(exc))

    def _batch_export_scale_bars(self) -> None:
        if not self.images:
            QMessageBox.information(self, "标尺", "请先打开一张或多张图片。")
            return

        output_dir = QFileDialog.getExistingDirectory(self, "批量导出标尺图")
        if not output_dir:
            return

        try:
            scale_bar_config = self.scale_bar_panel.get_config()
            batch_config = self.scale_bar_panel.get_batch_export_config()
        except Exception as exc:
            QMessageBox.warning(self, "标尺", str(exc))
            return

        exported_count = 0
        errors: list[str] = []
        used_paths: set[Path] = set()
        output_directory = Path(output_dir)
        for index, item in enumerate(self.images):
            try:
                source = render_preview_image(item)
                annotated = draw_scale_bar(source, scale_bar_config)
                output_path = self._batch_scale_bar_output_path(output_directory, item, index, batch_config, used_paths)
                export_image(annotated, str(output_path), dpi=batch_config.dpi)
                self.annotated_images[index] = annotated.copy()
                exported_count += 1
            except Exception as exc:
                item_name = getattr(item, "name", f"image_{index + 1}")
                errors.append(f"{item_name}: {exc}")

        if self.current_index is not None and self.current_index in self.annotated_images:
            self.render_current_image_preview(use_cached_annotation=True)

        self._persist_current_settings()

        if errors:
            message = f"已导出 {exported_count} 张图片。\n\n失败：\n" + "\n".join(errors)
            QMessageBox.warning(self, "标尺", message)
            return

        QMessageBox.information(self, "标尺", f"已导出 {exported_count} 张带标尺图片。")

    def _generate_montage(self, config: MontageConfig) -> None:
        if not self.images:
            QMessageBox.information(self, "拼图", "请先打开一张或多张图片。")
            return

        try:
            montage = self._render_montage(config)
            self._set_current_montage(montage, config)
            self.montage_preview_enabled = True
            self.current_montage_config = config
            self._persist_current_settings()
        except Exception as exc:
            QMessageBox.warning(self, "拼图", str(exc))

    def refresh_montage_preview(self) -> None:
        if not self.montage_preview_enabled:
            return
        if not self.images:
            return

        try:
            config = self.montage_panel.get_config(include_image_order=False)
            if self.current_montage_config is not None:
                # Image ordering is intentionally applied only by Generate Montage.
                config = replace(config, image_order=self.current_montage_config.image_order)
            montage = self._render_montage(config)
            self._set_current_montage(montage, config)
            self.current_montage_config = config
        except Exception as exc:
            QMessageBox.warning(self, "拼图", str(exc))

    def _render_montage(self, config: MontageConfig) -> Image.Image:
        preview_images = [
            self._montage_source_image(index, item, config)
            for index, item in enumerate(self.images)
        ]
        return create_montage(preview_images, config)

    def _montage_source_image(self, index: int, item: ImageItem, config: MontageConfig) -> Image.Image:
        if config.use_applied_scale_bars and index in self.annotated_images:
            return self.annotated_images[index].copy()
        return render_preview_image(item)

    def _set_current_montage(self, montage: Image.Image, config: MontageConfig) -> None:
        self.generated_montage = montage
        self.clean_preview_image = montage.copy()
        self.current_working_image = montage
        self.current_preview = montage.copy()
        self.current_index = None
        self.scale_bar_preview_enabled = False
        self.scale_bar_apply_target_index = None
        self.current_export_dpi = config.dpi
        self._clear_list_selection()
        self.preview_canvas.set_measurement_line(None)
        self.measurement_panel.set_measurement_summary(None)
        self.preview_canvas.set_image(self.current_preview)
        self.measurement_panel.set_coordinate_bounds(self.current_preview.width, self.current_preview.height)

    def _export_current(self) -> None:
        if self.current_working_image is None:
            QMessageBox.information(self, "导出当前图像", NO_EXPORT_MESSAGE)
            return

        output_path, selected_filter = QFileDialog.getSaveFileName(
            self,
            "导出当前图像",
            "",
            "PNG (*.png);;JPEG (*.jpg *.jpeg);;TIFF (*.tif *.tiff)",
        )
        if not output_path:
            return

        output_path = self._ensure_export_suffix(output_path, selected_filter)
        if self._matches_original_path(output_path):
            QMessageBox.warning(self, "导出当前图像", "导出路径与已打开的原始图片相同，请选择新的文件名。")
            return

        try:
            export_image(self.current_working_image, output_path, dpi=self._export_dpi_value())
        except Exception as exc:
            QMessageBox.warning(self, "导出当前图像", str(exc))

    def _export_dpi_value(self) -> int:
        """Montage exports use the montage DPI; single-image exports follow the 导出 DPI setting."""
        if self.generated_montage is not None:
            return self.current_export_dpi
        try:
            return self.scale_bar_panel.get_batch_export_config().dpi
        except ValueError:
            return self.current_export_dpi

    def _ensure_clean_preview_image(self) -> bool:
        if self.clean_preview_image is not None:
            return True
        if self._current_image_item() is None:
            return False
        self.render_current_image_preview()
        return True

    def _clear_current_image_state(self, message: str) -> None:
        self.current_index = None
        self.clean_preview_image = None
        self.current_preview = None
        self.current_working_image = None
        self.generated_montage = None
        self.scale_bar_preview_enabled = False
        self.montage_preview_enabled = False
        self.scale_bar_apply_target_index = None
        self.current_montage_config = None
        self.current_export_dpi = 300
        self.measurement_panel.set_measurement_summary(None)
        self.measurement_panel.set_coordinate_bounds(None, None)
        self.preview_canvas.set_message(message)

    def _on_measurement_changed(self, line: object) -> None:
        if not isinstance(line, MeasurementLine):
            return
        if self.current_index is not None:
            self.measurement_lines[self.current_index] = line
        self._refresh_measurement_summary()

    def _on_measurement_cleared(self) -> None:
        if self.current_index is not None:
            self.measurement_lines.pop(self.current_index, None)
        self.measurement_panel.set_measurement_summary(None)

    def _restore_current_measurement_line(self) -> None:
        line = self.measurement_lines.get(self.current_index) if self.current_index is not None else None
        self.preview_canvas.set_measurement_line(line)
        self._refresh_measurement_summary()

    def _refresh_measurement_summary(self, *args: object) -> None:
        line = self.preview_canvas.measurement_line()
        if line is None:
            self.measurement_panel.set_measurement_summary(None)
            return

        real_length_text = self._measurement_real_length_text(line)
        self.measurement_panel.set_measurement_summary(
            line.pixel_length,
            real_length_text,
            line.angle_degrees,
            line,
        )

    def _measurement_real_length_text(self, line: MeasurementLine) -> str | None:
        try:
            config = self.scale_bar_panel.get_config()
            output_unit = config.length_unit
            real_length = calculate_real_length_from_px(
                line.pixel_length,
                output_unit,
                config.calibration_length_value,
                config.calibration_length_unit,
                config.calibration_pixels,
            )
            return f"{real_length:.6g} {format_unit_for_display(output_unit)}"
        except ValueError:
            return None

    def _set_calibration_from_measurement(self) -> None:
        line = self.preview_canvas.measurement_line()
        if line is None or line.pixel_length <= 0:
            QMessageBox.information(self, "测量", "请先在预览图上拖出一条测量线。")
            return

        try:
            known_length_value, known_unit = self.measurement_panel.get_known_length()
            self.scale_bar_panel.set_calibration(
                known_length_value,
                known_unit,
                line.pixel_length,
            )
            self._refresh_measurement_summary()
            self._persist_current_settings()
        except Exception as exc:
            QMessageBox.warning(self, "测量", str(exc))

    def _clear_measurement(self) -> None:
        self.preview_canvas.clear_measurement()

    def _set_measurement_line_from_panel(self, line: object) -> None:
        if not isinstance(line, MeasurementLine):
            return
        if self.current_preview is None:
            return
        self.preview_canvas.set_measurement_line(line)
        current_line = self.preview_canvas.measurement_line()
        if current_line is not None:
            self._on_measurement_changed(current_line)

    def _sync_measurement_interaction(self, *args: object) -> None:
        measurement_tab_active = hasattr(self, "tabs") and self.tabs.currentIndex() == 0
        enabled = measurement_tab_active and self.measurement_panel.is_measurement_tool_enabled()
        self.preview_canvas.set_measurement_enabled(enabled)

    def _clear_list_selection(self) -> None:
        self.image_list.blockSignals(True)
        self.image_list.clearSelection()
        self.image_list.setCurrentRow(-1)
        self.image_list.blockSignals(False)

    @staticmethod
    def _scrollable_panel(panel: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        return scroll

    def _image_list_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.image_list)
        layout.addWidget(self.remove_images_button)
        return panel

    def _current_image_item(self) -> ImageItem | None:
        if self.current_index is None:
            return None
        if self.current_index < 0 or self.current_index >= len(self.images):
            return None
        return self.images[self.current_index]

    def _matches_original_path(self, output_path: str) -> bool:
        resolved_output = Path(output_path).resolve()
        return any(Path(item.path).resolve() == resolved_output for item in self.images)

    @staticmethod
    def _batch_scale_bar_output_path(
        output_dir: Path,
        item: ImageItem,
        index: int,
        config: BatchExportConfig,
        used_paths: set[Path],
    ) -> Path:
        stem = Path(getattr(item, "name", "image")).stem or "image"
        try:
            rendered_stem = config.name_template.format(name=stem, index=index + 1)
        except (KeyError, IndexError, ValueError) as exc:
            raise ValueError("Batch export filename template may only use {name} and {index}.") from exc

        rendered_stem = MainWindow._sanitize_filename_stem(rendered_stem)
        suffix = BATCH_EXPORT_SUFFIXES.get(config.file_format)
        if suffix is None:
            raise ValueError(f"Unsupported batch export format: {config.file_format}")

        candidate = output_dir / f"{rendered_stem}{suffix}"
        counter = 2
        while candidate.exists() or candidate.resolve() in used_paths:
            candidate = output_dir / f"{rendered_stem}_{counter}{suffix}"
            counter += 1
        used_paths.add(candidate.resolve())
        return candidate

    @staticmethod
    def _sanitize_filename_stem(stem: str) -> str:
        safe = "".join(
            "_" if char in INVALID_FILENAME_CHARS or ord(char) < 32 else char
            for char in stem
        )
        safe = safe.strip().strip(".")
        return safe or "image"

    @staticmethod
    def _ensure_export_suffix(output_path: str, selected_filter: str) -> str:
        path = Path(output_path)
        if path.suffix:
            return str(path)
        if selected_filter.startswith("JPEG"):
            return str(path.with_suffix(".jpg"))
        if selected_filter.startswith("TIFF"):
            return str(path.with_suffix(".tif"))
        return str(path.with_suffix(".png"))

    def _load_saved_settings(self) -> None:
        settings = load_app_settings()
        self.scale_bar_panel.set_config(settings.scale_bar)
        self.scale_bar_panel.set_batch_export_config(settings.batch_export)
        self.montage_panel.set_config(settings.montage)

    def _persist_current_settings(self, *args: object) -> None:
        try:
            save_app_settings(self._current_app_settings())
        except (OSError, ValueError):
            return

    def closeEvent(self, event) -> None:  # noqa: ANN001 - Qt supplies a QCloseEvent.
        self._persist_current_settings()
        super().closeEvent(event)
