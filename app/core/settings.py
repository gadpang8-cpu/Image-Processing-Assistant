from __future__ import annotations

from dataclasses import Field, asdict, fields
import json
import os
from pathlib import Path
import sys
from typing import TypeVar

from app.core.calibration import normalize_unit
from app.core.image_model import AppSettings, BatchExportConfig, MontageConfig, ScaleBarConfig


SETTINGS_ENV_VAR = "SCIENTIFIC_IMAGE_EDITOR_SETTINGS"
SETTINGS_FILE_NAME = "settings.json"
SCALE_BAR_POSITIONS = {"top_left", "top_right", "bottom_left", "bottom_right"}
SCALE_BAR_LABEL_POSITIONS = {"above", "below"}
MONTAGE_SIZING_MODES = {"fixed_cell", "image_pixels"}
MONTAGE_IMAGE_POSITIONS = {"center", "top_left", "top_right", "bottom_left", "bottom_right"}
MONTAGE_FIT_MODES = {"contain", "cover", "stretch"}
MONTAGE_LABEL_FORMATS = {"plain_lowercase", "parenthesized_lowercase", "custom"}
MONTAGE_LABEL_POSITIONS = {"top_left", "top_right", "bottom_left", "bottom_right"}
BATCH_EXPORT_FORMATS = {"png", "jpg", "tif"}

T = TypeVar("T")
_INVALID = object()


def default_settings_path() -> Path:
    override = os.environ.get(SETTINGS_ENV_VAR)
    if override:
        return Path(override)

    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "ScientificImageEditor" / SETTINGS_FILE_NAME


def load_app_settings(path: Path | None = None) -> AppSettings:
    settings_path = path or default_settings_path()
    if not settings_path.exists():
        return AppSettings()

    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppSettings()

    return app_settings_from_dict(data)


def app_settings_from_dict(data: object) -> AppSettings:
    """Build an ``AppSettings`` from a raw mapping, ignoring unknown keys.

    Reuses the same per-field coercion as settings loading so that malformed or
    partial payloads (for example saved parameter templates) never raise.
    """
    if not isinstance(data, dict):
        return AppSettings()

    return AppSettings(
        scale_bar=_build_dataclass(ScaleBarConfig, data.get("scale_bar", {})),
        montage=_build_dataclass(MontageConfig, data.get("montage", {})),
        batch_export=_build_dataclass(BatchExportConfig, data.get("batch_export", {})),
    )


def save_app_settings(settings: AppSettings, path: Path | None = None) -> None:
    settings_path = path or default_settings_path()
    payload = asdict(settings)
    atomic_write_text(settings_path, json.dumps(payload, ensure_ascii=False, indent=2))


def atomic_write_text(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` atomically so a crash never leaves a truncated file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_name(path.name + ".tmp")
    temp_path.write_text(text, encoding="utf-8")
    os.replace(temp_path, path)


def _build_dataclass(cls: type[T], raw_data: object) -> T:
    if not isinstance(raw_data, dict):
        return cls()

    defaults = cls()
    data = {}
    for field in fields(cls):
        if field.name not in raw_data:
            continue
        value = _coerce_field_value(field, getattr(defaults, field.name, None), raw_data[field.name])
        if value is not _INVALID:
            data[field.name] = value

    try:
        return cls(**data)
    except (TypeError, ValueError):
        return cls()


def _coerce_field_value(field: Field[object], default_value: object, raw_value: object) -> object:
    if raw_value is None:
        return None if _field_allows_none(field) else _INVALID

    if field.name == "image_order":
        return _coerce_image_order(raw_value)

    field_type = _field_type_name(field)
    if field_type in {"bool", "bool | None"}:
        return raw_value if isinstance(raw_value, bool) else _INVALID

    if field_type == "float":
        if isinstance(raw_value, (int, float)) and not isinstance(raw_value, bool):
            return float(raw_value)
        return _INVALID

    if field_type in {"int", "int | None"}:
        return raw_value if isinstance(raw_value, int) and not isinstance(raw_value, bool) else _INVALID

    if field_type == "str":
        return _coerce_string_field(field.name, raw_value, default_value)

    if isinstance(default_value, tuple):
        return _coerce_tuple_like(default_value, raw_value)

    return raw_value


def _field_type_name(field: Field[object]) -> str:
    field_type = field.type
    if isinstance(field_type, str):
        return field_type
    return getattr(field_type, "__name__", str(field_type))


def _field_allows_none(field: Field[object]) -> bool:
    return field.default is None


def _coerce_string_field(field_name: str, raw_value: object, default_value: object) -> object:
    if not isinstance(raw_value, str):
        return _INVALID

    if field_name in {"length_unit", "calibration_length_unit"}:
        try:
            normalize_unit(raw_value)
        except ValueError:
            return _INVALID
        return raw_value

    label_positions = (
        SCALE_BAR_LABEL_POSITIONS
        if default_value in SCALE_BAR_LABEL_POSITIONS
        else MONTAGE_LABEL_POSITIONS
    )
    enum_values = {
        "position": SCALE_BAR_POSITIONS,
        "label_position": label_positions,
        "sizing_mode": MONTAGE_SIZING_MODES,
        "image_position": MONTAGE_IMAGE_POSITIONS,
        "fit_mode": MONTAGE_FIT_MODES,
        "label_format": MONTAGE_LABEL_FORMATS,
        "file_format": BATCH_EXPORT_FORMATS,
    }.get(field_name)
    if enum_values is not None and raw_value not in enum_values:
        return _INVALID

    if field_name == "label_start":
        start = raw_value.strip().lower()
        if len(start) != 1 or not ("a" <= start <= "z"):
            return _INVALID
        return start

    return raw_value


def _coerce_tuple_like(default_value: tuple[object, ...], raw_value: object) -> object:
    if not isinstance(raw_value, (list, tuple)):
        return _INVALID

    values = tuple(raw_value)
    if len(values) != len(default_value):
        return _INVALID

    if all(isinstance(default, int) and not isinstance(default, bool) for default in default_value):
        if all(isinstance(value, int) and not isinstance(value, bool) for value in values):
            return values
        return _INVALID

    return values


def _coerce_image_order(raw_value: object) -> object:
    if not isinstance(raw_value, (list, tuple)):
        return _INVALID

    order: list[int | None] = []
    for value in raw_value:
        if value is None:
            order.append(None)
        elif isinstance(value, int) and not isinstance(value, bool):
            order.append(value)
        else:
            return _INVALID
    return tuple(order)
