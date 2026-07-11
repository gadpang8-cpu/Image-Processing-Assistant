from __future__ import annotations

from app.core.image_model import AppSettings, BatchExportConfig, MontageConfig, ScaleBarConfig
from app.core.templates import (
    delete_template,
    list_templates,
    load_template,
    rename_template,
    save_template,
)


def _sample_settings() -> AppSettings:
    return AppSettings(
        scale_bar=ScaleBarConfig(length_value=12.5, calibration_pixels=9, label_bold=True),
        montage=MontageConfig(rows=3, columns=2, dpi=600, label_background=True),
        batch_export=BatchExportConfig(file_format="jpg", name_template="{index}_{name}", dpi=450),
    )


def test_save_and_load_round_trip(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("figure", _sample_settings(), path=path)

    loaded = load_template("figure", path=path)
    assert loaded is not None
    assert loaded.scale_bar.length_value == 12.5
    assert loaded.scale_bar.label_bold is True
    assert loaded.montage.rows == 3
    assert loaded.montage.dpi == 600
    assert loaded.batch_export.file_format == "jpg"
    assert loaded.batch_export.dpi == 450


def test_list_templates_sorted_case_insensitive(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("Beta", AppSettings(), path=path)
    save_template("alpha", AppSettings(), path=path)

    assert list_templates(path=path) == ["alpha", "Beta"]


def test_save_overwrites_existing_name(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("t", AppSettings(scale_bar=ScaleBarConfig(length_value=5)), path=path)
    save_template("t", AppSettings(scale_bar=ScaleBarConfig(length_value=99)), path=path)

    assert list_templates(path=path) == ["t"]
    loaded = load_template("t", path=path)
    assert loaded is not None
    assert loaded.scale_bar.length_value == 99


def test_delete_template(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("t", AppSettings(), path=path)

    assert delete_template("t", path=path) is True
    assert delete_template("t", path=path) is False
    assert list_templates(path=path) == []


def test_rename_template(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("old", AppSettings(), path=path)
    save_template("taken", AppSettings(), path=path)

    assert rename_template("missing", "x", path=path) is False
    assert rename_template("old", "taken", path=path) is False
    assert rename_template("old", "new", path=path) is True
    assert list_templates(path=path) == ["new", "taken"]


def test_load_missing_template_returns_none(tmp_path) -> None:
    path = tmp_path / "templates.json"
    assert load_template("nope", path=path) is None


def test_empty_name_is_rejected(tmp_path) -> None:
    path = tmp_path / "templates.json"
    for name in ("", "   "):
        try:
            save_template(name, AppSettings(), path=path)
        except ValueError:
            continue
        raise AssertionError("empty template name should raise ValueError")


def test_malformed_file_is_ignored(tmp_path) -> None:
    path = tmp_path / "templates.json"
    path.write_text("not json at all", encoding="utf-8")

    assert list_templates(path=path) == []
    # Saving still works after a corrupt file.
    save_template("recovered", AppSettings(), path=path)
    assert list_templates(path=path) == ["recovered"]


def test_partial_payload_is_coerced_to_defaults(tmp_path) -> None:
    path = tmp_path / "templates.json"
    path.write_text(
        '{"partial": {"scale_bar": {"length_value": 7.0, "dpi": "bad"}}}',
        encoding="utf-8",
    )

    loaded = load_template("partial", path=path)
    assert loaded is not None
    assert loaded.scale_bar.length_value == 7.0
    # Missing montage/batch sections fall back to defaults instead of raising.
    assert loaded.montage.rows == MontageConfig().rows
    assert loaded.batch_export.file_format == BatchExportConfig().file_format


def test_save_template_leaves_no_temp_file(tmp_path) -> None:
    path = tmp_path / "templates.json"
    save_template("t", AppSettings(), path=path)

    assert path.exists()
    assert list(tmp_path.glob("*.tmp")) == []
