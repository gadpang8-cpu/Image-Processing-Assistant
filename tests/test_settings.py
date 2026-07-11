from __future__ import annotations

from app.core.image_model import AppSettings, BatchExportConfig, MontageConfig, ScaleBarConfig
from app.core.settings import _build_dataclass, load_app_settings, save_app_settings


def test_settings_round_trip_preserves_config_values(tmp_path) -> None:
    path = tmp_path / "settings.json"
    settings = AppSettings(
        scale_bar=ScaleBarConfig(
            length_value=12.5,
            calibration_length_value=2,
            calibration_pixels=9,
            color=(255, 0, 0),
            label_bold=True,
            label_position="below",
        ),
        montage=MontageConfig(
            rows=3,
            columns=2,
            dpi=600,
            middle_vertical_spacing_px=41,
            label_color=(255, 255, 0),
            label_background=True,
            label_format="custom",
            label_custom_template="Panel {index}: {label}",
        ),
        batch_export=BatchExportConfig(file_format="jpg", name_template="{index}_{name}", dpi=450),
    )

    save_app_settings(settings, path)
    loaded = load_app_settings(path)

    assert loaded.scale_bar.length_value == 12.5
    assert loaded.scale_bar.color == (255, 0, 0)
    assert loaded.scale_bar.label_bold is True
    assert loaded.scale_bar.label_position == "below"
    assert loaded.montage.dpi == 600
    assert loaded.montage.middle_vertical_spacing_px == 41
    assert loaded.montage.label_color == (255, 255, 0)
    assert loaded.montage.label_background is True
    assert loaded.montage.label_format == "custom"
    assert loaded.montage.label_custom_template == "Panel {index}: {label}"
    assert loaded.batch_export.file_format == "jpg"
    assert loaded.batch_export.name_template == "{index}_{name}"
    assert loaded.batch_export.dpi == 450


def test_invalid_settings_file_falls_back_to_defaults(tmp_path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("{not valid json", encoding="utf-8")

    loaded = load_app_settings(path)

    assert loaded.scale_bar == ScaleBarConfig()
    assert loaded.montage == MontageConfig()
    assert loaded.batch_export == BatchExportConfig()


def test_invalid_settings_field_type_falls_back_field_by_field() -> None:
    config = _build_dataclass(MontageConfig, {"rows": "bad", "columns": 3})

    assert config.rows == MontageConfig().rows
    assert config.columns == 3


def test_settings_float_fields_accept_decimal_values() -> None:
    config = _build_dataclass(ScaleBarConfig, {"length_value": 12.5})

    assert config.length_value == 12.5


def test_invalid_settings_enum_field_falls_back_field_by_field() -> None:
    config = _build_dataclass(ScaleBarConfig, {"length_unit": "inch", "length_value": 12.5})

    assert config.length_unit == ScaleBarConfig().length_unit
    assert config.length_value == 12.5


def test_save_app_settings_leaves_no_temp_file(tmp_path) -> None:
    path = tmp_path / "settings.json"
    save_app_settings(AppSettings(), path=path)

    assert path.exists()
    assert list(tmp_path.glob("*.tmp")) == []
