from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox, QAbstractItemView

import app.ui.main_window as main_window_module
from app.core.image_model import BatchExportConfig, MeasurementLine, MontageConfig
from app.ui.main_window import MainWindow


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _rgb_pixel(image: Image.Image) -> tuple[int, int, int]:
    return tuple(int(value) for value in np.asarray(image)[0, 0, :3])


def test_open_images_auto_renders_first_imported_image(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "sample.png"
    Image.new("L", (10, 10), 7).save(path)
    calls = {"render": 0}

    def render_preview(item):
        calls["render"] += 1
        return Image.new("RGB", (20, 20), (7, 7, 7))

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: ([str(path)], ""))
    monkeypatch.setattr(main_window_module, "render_preview_image", render_preview)
    window = MainWindow()

    window._open_images()

    assert len(window.images) == 1
    assert window.current_index == 0
    assert window.clean_preview_image is not None
    assert window.current_preview is not None
    assert window.current_working_image is not None
    assert window.preview_canvas._pixmap is not None
    assert calls["render"] == 1


def test_select_image_auto_renders_selected_image_without_modifying_original(tmp_path, monkeypatch) -> None:
    _app()
    paths = []
    source_arrays = []
    for index, value in enumerate([10, 200]):
        path = tmp_path / f"sample_{index}.png"
        data = np.full((10, 10), value, dtype=np.uint8)
        Image.fromarray(data).save(path)
        paths.append(str(path))
        source_arrays.append(data)

    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: (paths, ""))
    window = MainWindow()
    window._open_images()
    originals_before = [item.original_array.copy() for item in window.images]

    window.image_list.setCurrentRow(1)

    assert window.current_index == 1
    assert window.clean_preview_image is not None
    assert window.current_preview is not None
    assert window.current_working_image is not None
    assert np.asarray(window.current_preview)[0, 0] == source_arrays[1][0, 0]
    for item, before in zip(window.images, originals_before):
        np.testing.assert_array_equal(item.original_array, before)


def test_image_list_supports_multi_select_delete_shortcut() -> None:
    _app()
    window = MainWindow()

    assert window.image_list.selectionMode() == QAbstractItemView.SelectionMode.ExtendedSelection
    assert window.remove_images_shortcut.context() == Qt.ShortcutContext.WidgetShortcut


def test_right_tabs_are_ordered_measurement_scale_bar_montage() -> None:
    _app()
    window = MainWindow()

    assert [window.tabs.tabText(index) for index in range(window.tabs.count())] == ["测量", "标尺", "拼图"]


def test_measurement_interaction_follows_tab_and_tool_switch() -> None:
    _app()
    window = MainWindow()

    assert window.preview_canvas.measurement_enabled() is True

    window.tabs.setCurrentIndex(1)

    assert window.preview_canvas.measurement_enabled() is False

    window.tabs.setCurrentIndex(0)

    assert window.preview_canvas.measurement_enabled() is True

    window.measurement_panel.measurement_tool_checkbox.setChecked(False)

    assert window.preview_canvas.measurement_enabled() is False

    window.tabs.setCurrentIndex(2)
    window.measurement_panel.measurement_tool_checkbox.setChecked(True)

    assert window.preview_canvas.measurement_enabled() is False


def test_remove_selected_image_button_removes_current_and_selects_next(monkeypatch) -> None:
    _app()
    items = [
        SimpleNamespace(name="a.png"),
        SimpleNamespace(name="b.png"),
        SimpleNamespace(name="c.png"),
    ]
    previews = {
        id(items[0]): Image.new("RGB", (10, 10), (10, 0, 0)),
        id(items[1]): Image.new("RGB", (10, 10), (20, 0, 0)),
        id(items[2]): Image.new("RGB", (10, 10), (30, 0, 0)),
    }
    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: previews[id(item)].copy())
    window = MainWindow()
    window.images = items.copy()
    window.image_list.addItems([item.name for item in items])
    window.image_list.setCurrentRow(1)

    window.remove_images_button.click()

    assert window.images == [items[0], items[2]]
    assert window.image_list.count() == 2
    assert window.image_list.item(1).text() == "c.png"
    assert window.current_index == 1
    assert window.current_working_image is not None
    assert _rgb_pixel(window.current_working_image) == (30, 0, 0)


def test_remove_multiple_images_rebuilds_annotation_cache(monkeypatch) -> None:
    _app()
    items = [SimpleNamespace(name=f"{index}.png") for index in range(4)]
    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: Image.new("RGB", (10, 10)))
    window = MainWindow()
    window.images = items.copy()
    window.image_list.addItems([item.name for item in items])
    window.current_index = 2
    window.annotated_images = {
        0: Image.new("RGB", (1, 1), (10, 0, 0)),
        1: Image.new("RGB", (1, 1), (20, 0, 0)),
        2: Image.new("RGB", (1, 1), (30, 0, 0)),
        3: Image.new("RGB", (1, 1), (40, 0, 0)),
    }
    window.image_list.item(1).setSelected(True)
    window.image_list.item(3).setSelected(True)

    window._remove_selected_images()

    assert window.images == [items[0], items[2]]
    assert set(window.annotated_images) == {0, 1}
    assert _rgb_pixel(window.annotated_images[0]) == (10, 0, 0)
    assert _rgb_pixel(window.annotated_images[1]) == (30, 0, 0)
    assert window.current_index == 1


def test_remove_all_selected_images_clears_state() -> None:
    _app()
    window = MainWindow()
    window.images = [SimpleNamespace(name="a.png"), SimpleNamespace(name="b.png")]
    window.image_list.addItems(["a.png", "b.png"])
    window.annotated_images = {0: Image.new("RGB", (1, 1))}
    window.current_index = 0
    window.current_working_image = Image.new("RGB", (1, 1))
    window.generated_montage = Image.new("RGB", (1, 1))
    window.montage_preview_enabled = True
    window.image_list.selectAll()

    window._remove_selected_images()

    assert window.images == []
    assert window.image_list.count() == 0
    assert window.annotated_images == {}
    assert window.current_index is None
    assert window.current_working_image is None
    assert window.generated_montage is None
    assert window.montage_preview_enabled is False


def test_reload_preview_regenerates_current_display_image(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "sample.png"
    Image.new("L", (10, 10), 7).save(path)
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: ([str(path)], ""))
    window = MainWindow()
    window._open_images()
    calls = {"render": 0}

    def render_preview(item):
        calls["render"] += 1
        return Image.new("RGB", (20, 20), (calls["render"], 0, 0))

    monkeypatch.setattr(main_window_module, "render_preview_image", render_preview)

    window._display_preview()

    assert calls["render"] == 1
    assert window.clean_preview_image is not None
    assert np.asarray(window.clean_preview_image)[0, 0, 0] == 1
    assert window.scale_bar_preview_enabled is False


def test_scale_bar_parameter_change_refreshes_without_stacking(monkeypatch) -> None:
    _app()
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: None)
    window = MainWindow()
    window.clean_preview_image = Image.new("RGB", (100, 100), (0, 0, 0))
    window.current_working_image = window.clean_preview_image.copy()
    window.current_preview = window.clean_preview_image.copy()
    window.scale_bar_panel.show_text_checkbox.setChecked(False)

    window._preview_scale_bar()
    window.scale_bar_panel.length_input.setValue(10)

    assert window.current_working_image is not None
    pixels = np.asarray(window.current_working_image)
    assert int((pixels[79, :, 0] == 255).sum()) == 40


def test_applied_scale_bar_is_used_by_montage(monkeypatch) -> None:
    _app()
    window = MainWindow()
    source_item = object()
    window.images = [source_item]
    window.current_index = 0
    window.clean_preview_image = Image.new("RGB", (100, 100), (0, 0, 0))
    window.current_working_image = window.clean_preview_image.copy()
    window.current_preview = window.clean_preview_image.copy()
    window.scale_bar_panel.show_text_checkbox.setChecked(False)
    window.scale_bar_panel.length_input.setValue(10)
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )

    window._apply_scale_bar()
    window._generate_montage(
        MontageConfig(
            rows=1,
            columns=1,
            cell_width=100,
            cell_height=100,
            horizontal_spacing_px=0,
            vertical_spacing_px=0,
            label_enabled=False,
        )
    )

    assert 0 in window.annotated_images
    assert window.current_working_image is not None
    pixels = np.asarray(window.current_working_image)
    assert int((pixels[79, :, 0] == 255).sum()) == 40


def test_applied_scale_bar_persists_when_reselecting_image(monkeypatch) -> None:
    _app()
    item_a = object()
    item_b = object()
    window = MainWindow()
    window.images = [item_a, item_b]
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )
    window.scale_bar_panel.show_text_checkbox.setChecked(False)
    window.scale_bar_panel.length_input.setValue(10)

    window.select_image(0)
    window._apply_scale_bar()
    window.select_image(1)
    window.select_image(0)

    assert window.current_working_image is not None
    pixels = np.asarray(window.current_working_image)
    assert int((pixels[79, :, 0] == 255).sum()) == 40


def test_montage_can_ignore_applied_scale_bar(monkeypatch) -> None:
    _app()
    window = MainWindow()
    source_item = object()
    window.images = [source_item]
    window.current_index = 0
    window.clean_preview_image = Image.new("RGB", (100, 100), (0, 0, 0))
    window.current_working_image = window.clean_preview_image.copy()
    window.current_preview = window.clean_preview_image.copy()
    window.scale_bar_panel.show_text_checkbox.setChecked(False)
    window.scale_bar_panel.length_input.setValue(10)
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )

    window._apply_scale_bar()
    window._generate_montage(
        MontageConfig(
            rows=1,
            columns=1,
            cell_width=100,
            cell_height=100,
            horizontal_spacing_px=0,
            vertical_spacing_px=0,
            use_applied_scale_bars=False,
            label_enabled=False,
        )
    )

    assert 0 in window.annotated_images
    assert window.current_working_image is not None
    pixels = np.asarray(window.current_working_image)
    assert int((pixels[:, :, 0] == 255).sum()) == 0


def test_batch_export_scale_bars_exports_all_images_and_caches_results(tmp_path, monkeypatch) -> None:
    _app()
    output_dir = tmp_path / "exports"
    output_dir.mkdir()
    window = MainWindow()
    window.images = [
        SimpleNamespace(name="first.png"),
        SimpleNamespace(name="second.png"),
    ]
    window.current_index = 0
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args, **kwargs: str(output_dir))
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    window.scale_bar_panel.show_text_checkbox.setChecked(False)
    window.scale_bar_panel.length_input.setValue(10)

    window._batch_export_scale_bars()

    first_output = output_dir / "first_scale_bar.png"
    second_output = output_dir / "second_scale_bar.png"
    assert first_output.exists()
    assert second_output.exists()
    assert set(window.annotated_images) == {0, 1}
    assert window.current_working_image is not None
    pixels = np.asarray(window.current_working_image)
    assert int((pixels[79, :, 0] == 255).sum()) == 40
    with Image.open(first_output) as exported:
        exported_pixels = np.asarray(exported)
    assert int((exported_pixels[79, :, 0] == 255).sum()) == 40


def test_batch_export_scale_bars_uses_format_template_and_dpi(tmp_path, monkeypatch) -> None:
    _app()
    output_dir = tmp_path / "exports"
    output_dir.mkdir()
    window = MainWindow()
    window.images = [SimpleNamespace(name="样品 A.png")]
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args, **kwargs: str(output_dir))
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)
    window.scale_bar_panel.show_text_checkbox.setChecked(False)
    window.scale_bar_panel.length_input.setValue(10)
    window.scale_bar_panel.batch_format_combo.setCurrentIndex(
        window.scale_bar_panel.batch_format_combo.findData("jpg")
    )
    window.scale_bar_panel.batch_template_input.setText("{index}_{name}_标尺")
    window.scale_bar_panel.batch_dpi_input.setValue(600)

    window._batch_export_scale_bars()

    output_path = output_dir / "1_样品 A_标尺.jpg"
    assert output_path.exists()
    with Image.open(output_path) as exported:
        assert exported.format == "JPEG"
        assert exported.info.get("dpi") == (600, 600)


def test_batch_export_filename_template_replaces_path_separators() -> None:
    output_path = MainWindow._batch_scale_bar_output_path(
        Path("exports"),
        SimpleNamespace(name="sample.png"),
        0,
        BatchExportConfig(file_format="png", name_template="{index}/{name}", dpi=300),
        set(),
    )

    assert output_path.name == "1_sample.png"


def test_scale_bar_panel_reads_new_layout_controls() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.scale_bar_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.scale_bar_panel.label_position_combo.setCurrentIndex(
        window.scale_bar_panel.label_position_combo.findData("below")
    )
    window.scale_bar_panel.calibration_length_value_spin.setValue(10)
    window.scale_bar_panel.calibration_pixels_spin.setValue(40)
    window.scale_bar_panel.label_bold_checkbox.setChecked(True)
    window.scale_bar_panel.label_line_gap_input.setValue(12)
    window.scale_bar_panel.background_padding_x_input.setValue(22)
    window.scale_bar_panel.background_padding_y_input.setValue(18)
    window.scale_bar_panel.background_opacity_input.setValue(210)
    window.scale_bar_panel.margin_right_input.setValue(33)
    window.scale_bar_panel.margin_bottom_input.setValue(44)
    window.scale_bar_panel.margin_left_input.setValue(11)
    window.scale_bar_panel.margin_top_input.setValue(12)

    config = window.scale_bar_panel.get_config()

    assert config.calibration_length_value == 10
    assert config.calibration_length_unit == "µm"
    assert config.calibration_pixels == 40
    assert config.label_font_family == "Times New Roman"
    assert config.label_bold is True
    assert config.label_position == "below"
    assert config.label_line_gap_px == 12
    assert config.background_padding_x_px == 22
    assert config.background_padding_y_px == 18
    assert config.background_opacity == 210
    assert config.margin_right_px == 33
    assert config.margin_bottom_px == 44
    assert config.margin_left_px == 11
    assert config.margin_top_px == 12
    assert changed["count"] >= 11


def test_montage_panel_reads_label_controls() -> None:
    _app()
    window = MainWindow()

    window.montage_panel.sizing_mode_combo.setCurrentIndex(
        window.montage_panel.sizing_mode_combo.findData("image_pixels")
    )
    window.montage_panel.image_position_combo.setCurrentIndex(
        window.montage_panel.image_position_combo.findData("bottom_right")
    )
    window.montage_panel.image_order_input.setText("3,1,2,0")
    window.montage_panel.canvas_padding_input.setValue(25)
    window.montage_panel.horizontal_spacing_input.setValue(17)
    window.montage_panel.vertical_spacing_input.setValue(29)
    window.montage_panel.middle_vertical_spacing_input.setValue(41)
    window.montage_panel.dpi_input.setValue(600)
    window.montage_panel.use_applied_scale_bars_checkbox.setChecked(False)
    window.montage_panel.label_format_combo.setCurrentIndex(
        window.montage_panel.label_format_combo.findData("parenthesized_lowercase")
    )
    window.montage_panel.label_font_size_input.setValue(44)
    window.montage_panel.label_bold_checkbox.setChecked(True)
    window.montage_panel.label_color_combo.setCurrentIndex(window.montage_panel.label_color_combo.findData("yellow"))
    window.montage_panel.label_background_checkbox.setChecked(True)
    window.montage_panel.label_background_color_combo.setCurrentIndex(
        window.montage_panel.label_background_color_combo.findData("black")
    )
    window.montage_panel.label_background_padding_x_input.setValue(22)
    window.montage_panel.label_background_padding_y_input.setValue(18)
    window.montage_panel.label_background_opacity_input.setValue(190)
    window.montage_panel.label_position_combo.setCurrentIndex(
        window.montage_panel.label_position_combo.findData("bottom_right")
    )
    window.montage_panel.label_margin_left_input.setValue(10)
    window.montage_panel.label_margin_right_input.setValue(20)
    window.montage_panel.label_margin_top_input.setValue(30)
    window.montage_panel.label_margin_bottom_input.setValue(40)

    config = window.montage_panel.get_config()

    assert config.label_enabled is True
    assert config.sizing_mode == "image_pixels"
    assert config.image_position == "bottom_right"
    assert config.image_order == (2, 0, 1, None)
    assert config.canvas_padding_px == 25
    assert config.horizontal_spacing_px == 17
    assert config.vertical_spacing_px == 29
    assert config.middle_vertical_spacing_px == 41
    assert config.dpi == 600
    assert config.use_applied_scale_bars is False
    assert config.label_format == "parenthesized_lowercase"
    assert config.label_font_family == "Times New Roman"
    assert config.label_font_size_px == 44
    assert config.label_bold is True
    assert config.label_color == (255, 255, 0)
    assert config.label_background is True
    assert config.label_background_color == (0, 0, 0)
    assert config.label_background_padding_x_px == 22
    assert config.label_background_padding_y_px == 18
    assert config.label_background_opacity == 190
    assert config.label_position == "bottom_right"
    assert config.label_margin_left_px == 10
    assert config.label_margin_right_px == 20
    assert config.label_margin_top_px == 30
    assert config.label_margin_bottom_px == 40


def test_montage_panel_reads_custom_label_template() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.montage_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.montage_panel.label_format_combo.setCurrentIndex(
        window.montage_panel.label_format_combo.findData("custom")
    )
    window.montage_panel.label_custom_template_input.setText("{index}% - {label}")

    config = window.montage_panel.get_config()

    assert config.label_format == "custom"
    assert config.label_custom_template == "{index}% - {label}"
    assert not window.montage_panel.label_custom_template_input.isHidden()
    assert changed["count"] >= 2


def test_montage_panel_restores_custom_label_template() -> None:
    _app()
    window = MainWindow()

    window.montage_panel.set_config(
        MontageConfig(label_format="custom", label_custom_template="({index}) {label}")
    )

    assert window.montage_panel.label_format_combo.currentData() == "custom"
    assert window.montage_panel.label_custom_template_input.text() == "({index}) {label}"
    assert not window.montage_panel.label_custom_template_input.isHidden()


def test_window_settings_persist_between_instances() -> None:
    _app()
    first = MainWindow()
    first.scale_bar_panel.length_input.setValue(33)
    first.scale_bar_panel.label_bold_checkbox.setChecked(True)
    first.scale_bar_panel.batch_format_combo.setCurrentIndex(first.scale_bar_panel.batch_format_combo.findData("tif"))
    first.scale_bar_panel.batch_template_input.setText("{name}_published")
    first.montage_panel.dpi_input.setValue(600)
    first.montage_panel.middle_vertical_spacing_input.setValue(44)
    first._persist_current_settings()

    second = MainWindow()

    assert second.scale_bar_panel.length_input.value() == 33
    assert second.scale_bar_panel.label_bold_checkbox.isChecked() is True
    assert second.scale_bar_panel.batch_format_combo.currentData() == "tif"
    assert second.scale_bar_panel.batch_template_input.text() == "{name}_published"
    assert second.montage_panel.dpi_input.value() == 600
    assert second.montage_panel.middle_vertical_spacing_input.value() == 44


def test_montage_panel_restores_zero_middle_spacing() -> None:
    _app()
    window = MainWindow()

    window.montage_panel.set_config(MontageConfig(vertical_spacing_px=29, middle_vertical_spacing_px=0))

    assert window.montage_panel.middle_vertical_spacing_input.value() == 0


def test_montage_panel_hides_cell_size_controls_in_image_pixel_mode() -> None:
    _app()
    window = MainWindow()

    window.montage_panel.sizing_mode_combo.setCurrentIndex(
        window.montage_panel.sizing_mode_combo.findData("image_pixels")
    )

    assert window.montage_panel.cell_width_input.isHidden()
    assert window.montage_panel.cell_height_input.isHidden()

    window.montage_panel.sizing_mode_combo.setCurrentIndex(
        window.montage_panel.sizing_mode_combo.findData("fixed_cell")
    )

    assert not window.montage_panel.cell_width_input.isHidden()
    assert not window.montage_panel.cell_height_input.isHidden()


def test_montage_panel_rejects_duplicate_image_order() -> None:
    _app()
    window = MainWindow()
    window.montage_panel.image_order_input.setText("1,2,1")

    with pytest.raises(ValueError):
        window.montage_panel.get_config()


def test_montage_panel_emits_config_changed_except_image_order() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.montage_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.montage_panel.horizontal_spacing_input.setValue(window.montage_panel.horizontal_spacing_input.value() + 1)

    assert changed["count"] == 1

    window.montage_panel.image_order_input.setText("2,1")

    assert changed["count"] == 1


def test_montage_parameter_change_refreshes_current_preview(monkeypatch) -> None:
    _app()
    item_a = object()
    item_b = object()
    window = MainWindow()
    window.images = [item_a, item_b]
    previews = {
        item_a: Image.new("RGB", (10, 10), (255, 0, 0)),
        item_b: Image.new("RGB", (10, 10), (0, 255, 0)),
    }
    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: previews[item].copy())

    panel = window.montage_panel
    panel.sizing_mode_combo.setCurrentIndex(panel.sizing_mode_combo.findData("fixed_cell"))
    panel.rows_input.setValue(1)
    panel.columns_input.setValue(2)
    panel.cell_width_input.setValue(10)
    panel.cell_height_input.setValue(10)
    panel.horizontal_spacing_input.setValue(0)
    panel.vertical_spacing_input.setValue(0)
    panel.show_labels_checkbox.setChecked(False)

    window._generate_montage(panel.get_config())

    assert window.current_working_image is not None
    assert window.current_working_image.size == (20, 10)
    assert window.montage_preview_enabled is True

    panel.horizontal_spacing_input.setValue(5)

    assert window.current_working_image is not None
    assert window.current_working_image.size == (25, 10)
    assert window.current_export_dpi == panel.dpi_input.value()
    assert window.preview_canvas._pixmap is not None


def test_montage_image_order_only_applies_on_generate(monkeypatch) -> None:
    _app()
    item_a = object()
    item_b = object()
    window = MainWindow()
    window.images = [item_a, item_b]
    previews = {
        item_a: Image.new("RGB", (10, 10), (255, 0, 0)),
        item_b: Image.new("RGB", (10, 10), (0, 255, 0)),
    }
    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: previews[item].copy())

    panel = window.montage_panel
    panel.sizing_mode_combo.setCurrentIndex(panel.sizing_mode_combo.findData("fixed_cell"))
    panel.rows_input.setValue(1)
    panel.columns_input.setValue(2)
    panel.cell_width_input.setValue(10)
    panel.cell_height_input.setValue(10)
    panel.horizontal_spacing_input.setValue(0)
    panel.vertical_spacing_input.setValue(0)
    panel.show_labels_checkbox.setChecked(False)
    panel.image_order_input.setText("1,2")

    window._generate_montage(panel.get_config())

    assert window.current_working_image is not None
    assert tuple(np.asarray(window.current_working_image)[0, 0, :3]) == (255, 0, 0)

    panel.image_order_input.setText("2,1")

    assert window.current_working_image is not None
    assert tuple(np.asarray(window.current_working_image)[0, 0, :3]) == (255, 0, 0)

    panel.horizontal_spacing_input.setValue(1)

    assert window.current_working_image is not None
    assert window.current_working_image.size == (21, 10)
    assert tuple(np.asarray(window.current_working_image)[0, 0, :3]) == (255, 0, 0)

    window._generate_montage(panel.get_config())

    assert window.current_working_image is not None
    assert tuple(np.asarray(window.current_working_image)[0, 0, :3]) == (0, 255, 0)


def test_generate_montage_updates_current_export_dpi(monkeypatch) -> None:
    _app()
    window = MainWindow()
    window.images = [object()]

    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: Image.new("RGB", (10, 10)))

    window._generate_montage(MontageConfig(rows=1, columns=1, dpi=600, label_enabled=False))

    assert window.current_working_image is not None
    assert window.current_export_dpi == 600


def test_export_current_montage_passes_montage_dpi(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "derived.png"
    window = MainWindow()
    window.images = [SimpleNamespace(path=str(tmp_path / "source.png"))]
    monkeypatch.setattr(main_window_module, "render_preview_image", lambda item: Image.new("RGB", (10, 10)))
    window._generate_montage(MontageConfig(rows=1, columns=1, dpi=450, label_enabled=False))
    calls = {}

    def export(image, output_path, dpi=None):
        calls["image"] = image
        calls["output_path"] = output_path
        calls["dpi"] = dpi

    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(path), "PNG (*.png)"))
    monkeypatch.setattr(main_window_module, "export_image", export)

    window._export_current()

    assert calls["image"] is window.current_working_image
    assert calls["output_path"] == str(path)
    assert calls["dpi"] == 450


def test_export_current_single_image_follows_export_dpi_setting(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "derived.png"
    window = MainWindow()
    window.current_working_image = Image.new("RGB", (10, 10))
    window.scale_bar_panel.batch_dpi_input.setValue(450)
    calls = {}

    def export(image, output_path, dpi=None):
        calls["dpi"] = dpi

    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(path), "PNG (*.png)"))
    monkeypatch.setattr(main_window_module, "export_image", export)

    window._export_current()

    assert calls["dpi"] == 450


def test_export_current_can_choose_jpeg_suffix(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "derived"
    window = MainWindow()
    window.current_working_image = Image.new("RGBA", (10, 10))
    calls = {}

    def export(image, output_path, dpi=None):
        calls["image"] = image
        calls["output_path"] = output_path
        calls["dpi"] = dpi

    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(path), "JPEG (*.jpg *.jpeg)"))
    monkeypatch.setattr(main_window_module, "export_image", export)

    window._export_current()

    assert calls["output_path"] == str(path.with_suffix(".jpg"))
    assert calls["dpi"] == 300


def test_export_current_does_not_render_when_no_working_image(monkeypatch) -> None:
    _app()
    window = MainWindow()
    calls = {"render": 0, "message": 0}

    def render_preview(*args, **kwargs):
        calls["render"] += 1
        raise AssertionError("Export Current must not render raw images")

    def info(*args, **kwargs):
        calls["message"] += 1

    monkeypatch.setattr(main_window_module, "render_preview_image", render_preview)
    monkeypatch.setattr(QMessageBox, "information", info)

    window._export_current()

    assert calls["render"] == 0
    assert calls["message"] == 1


def test_export_current_refuses_original_path(tmp_path, monkeypatch) -> None:
    _app()
    path = tmp_path / "sample.png"
    Image.new("L", (10, 10), 7).save(path)
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args, **kwargs: ([str(path)], ""))
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args, **kwargs: (str(path), "PNG (*.png)"))
    calls = {"warning": 0, "export": 0}

    def warning(*args, **kwargs):
        calls["warning"] += 1

    def export(*args, **kwargs):
        calls["export"] += 1

    monkeypatch.setattr(QMessageBox, "warning", warning)
    monkeypatch.setattr(main_window_module, "export_image", export)
    window = MainWindow()
    window._open_images()

    window._export_current()

    assert calls["warning"] == 1
    assert calls["export"] == 0


def test_measurement_line_sets_scale_bar_calibration() -> None:
    _app()
    window = MainWindow()
    window.preview_canvas.set_image(Image.new("RGB", (100, 100)))
    line = MeasurementLine(0, 0, 30, 40)
    window.preview_canvas.set_measurement_line(line)
    window._on_measurement_changed(line)
    window.measurement_panel.known_length_input.setValue(10)

    window._set_calibration_from_measurement()

    assert window.scale_bar_panel.calibration_length_value_spin.value() == 10
    assert window.scale_bar_panel.calibration_length_unit_combo.currentText() == "µm"
    assert window.scale_bar_panel.calibration_pixels_spin.value() == 50
    assert window.measurement_panel.measurement_pixels_label.text().startswith("50.00 px")
    assert window.measurement_panel.measurement_real_length_label.text() == "10 µm"
    assert window.measurement_panel.measurement_angle_label.text() == "53.1°"


def test_measurement_coordinate_inputs_update_current_line() -> None:
    _app()
    window = MainWindow()
    window.current_preview = Image.new("RGB", (100, 100))
    window.preview_canvas.set_image(window.current_preview)
    window.measurement_panel.set_coordinate_bounds(100, 100)
    line = MeasurementLine(0, 0, 10, 0)
    window.preview_canvas.set_measurement_line(line)
    window._on_measurement_changed(line)

    window.measurement_panel.end_x_input.setValue(20)

    assert window.preview_canvas.measurement_line() == MeasurementLine(0, 0, 20, 0)
    assert window.measurement_panel.measurement_delta_label.text() == "ΔX 20.00 px，ΔY 0.00 px"


def test_measurement_line_is_restored_when_reselecting_image(monkeypatch) -> None:
    _app()
    item_a = object()
    item_b = object()
    window = MainWindow()
    window.images = [item_a, item_b]
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (100, 100), (0, 0, 0)),
    )

    window.select_image(0)
    line = MeasurementLine(1, 2, 11, 2)
    window.preview_canvas.set_measurement_line(line)
    window._on_measurement_changed(line)
    window.select_image(1)

    assert window.preview_canvas.measurement_line() is None

    window.select_image(0)

    assert window.preview_canvas.measurement_line() == line


def test_scale_bar_panel_set_config_emits_config_changed_once() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.scale_bar_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.scale_bar_panel.set_config(
        main_window_module.AppSettings().scale_bar.__class__(
            length_value=33, calibration_pixels=9, label_bold=True, margin_left_px=5
        )
    )

    assert changed["count"] == 1
    assert window.scale_bar_panel.length_input.value() == 33


def test_montage_panel_set_config_emits_config_changed_once() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.montage_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.montage_panel.set_config(MontageConfig(rows=3, columns=1, dpi=600, label_bold=True))

    assert changed["count"] == 1
    assert window.montage_panel.rows_input.value() == 3


def test_set_calibration_emits_config_changed_once() -> None:
    _app()
    window = MainWindow()
    changed = {"count": 0}
    window.scale_bar_panel.configChanged.connect(lambda: changed.__setitem__("count", changed["count"] + 1))

    window.scale_bar_panel.set_calibration(10, "µm", 40)

    assert changed["count"] == 1
    assert window.scale_bar_panel.calibration_pixels_spin.value() == 40


def test_apply_template_does_not_warn_on_transient_montage_states(monkeypatch) -> None:
    from app.core.image_model import AppSettings
    from app.core.templates import save_template

    _app()
    item_a = object()
    item_b = object()
    window = MainWindow()
    window.images = [item_a, item_b]
    monkeypatch.setattr(
        main_window_module,
        "render_preview_image",
        lambda item: Image.new("RGB", (10, 10)),
    )
    warnings = {"count": 0}
    monkeypatch.setattr(QMessageBox, "warning", lambda *args, **kwargs: warnings.__setitem__("count", warnings["count"] + 1))
    monkeypatch.setattr(QMessageBox, "information", lambda *args, **kwargs: None)

    # Active montage preview: 2 rows x 1 column holding both images.
    window._generate_montage(MontageConfig(rows=2, columns=1, dpi=300, label_enabled=False))
    assert window.montage_preview_enabled is True

    # Template flips the grid to 1 row x 2 columns. Writing rows first would
    # create a transient 1x1 grid that cannot hold 2 images; the old per-widget
    # signal path popped a warning dialog for that intermediate state.
    template = AppSettings()
    template.montage = MontageConfig(rows=1, columns=2, dpi=300, label_enabled=False)
    save_template("switch-grid", template)

    window._apply_template("switch-grid")

    assert warnings["count"] == 0
    assert window.current_working_image is not None
    assert window.montage_panel.rows_input.value() == 1
    assert window.montage_panel.columns_input.value() == 2
