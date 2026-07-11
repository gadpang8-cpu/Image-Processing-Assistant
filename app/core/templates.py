"""Named parameter templates (presets).

A template stores a full ``AppSettings`` snapshot (scale bar, montage and batch
export configuration) under a user-chosen name so that a whole set of parameters
can be saved once and re-applied later. Templates are kept in a single
``templates.json`` next to the app settings file, as a mapping of
``{name: payload}`` where ``payload`` is the ``asdict(AppSettings)`` output plus
a ``created_at`` timestamp.

Loading always goes through :func:`app.core.settings.app_settings_from_dict`, so
partial or malformed template entries are coerced back to safe defaults instead
of raising.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from app.core.image_model import AppSettings
from app.core.settings import app_settings_from_dict, atomic_write_text, default_settings_path


TEMPLATES_ENV_VAR = "SCIENTIFIC_IMAGE_EDITOR_TEMPLATES"
TEMPLATES_FILE_NAME = "templates.json"


def default_templates_path() -> Path:
    override = os.environ.get(TEMPLATES_ENV_VAR)
    if override:
        return Path(override)
    return default_settings_path().parent / TEMPLATES_FILE_NAME


def list_templates(path: Path | None = None) -> list[str]:
    """Return template names sorted case-insensitively."""
    store = _read_all(path or default_templates_path())
    return sorted(store.keys(), key=str.casefold)


def load_template(name: str, path: Path | None = None) -> AppSettings | None:
    """Return the ``AppSettings`` for ``name`` or ``None`` if it is missing."""
    store = _read_all(path or default_templates_path())
    entry = store.get(name)
    if not isinstance(entry, dict):
        return None
    return app_settings_from_dict(entry)


def save_template(name: str, settings: AppSettings, path: Path | None = None) -> None:
    """Create or overwrite the template ``name`` with ``settings``."""
    name = name.strip()
    if not name:
        raise ValueError("Template name must not be empty.")

    templates_path = path or default_templates_path()
    store = _read_all(templates_path)
    payload = asdict(settings)
    payload["created_at"] = datetime.now(timezone.utc).isoformat()
    store[name] = payload
    _write_all(templates_path, store)


def delete_template(name: str, path: Path | None = None) -> bool:
    """Delete ``name``; return ``True`` if it existed."""
    templates_path = path or default_templates_path()
    store = _read_all(templates_path)
    if name not in store:
        return False
    del store[name]
    _write_all(templates_path, store)
    return True


def rename_template(old_name: str, new_name: str, path: Path | None = None) -> bool:
    """Rename ``old_name`` to ``new_name``.

    Returns ``False`` when the source is missing or the target already exists.
    """
    new_name = new_name.strip()
    if not new_name:
        raise ValueError("Template name must not be empty.")

    templates_path = path or default_templates_path()
    store = _read_all(templates_path)
    if old_name not in store or (new_name != old_name and new_name in store):
        return False
    store[new_name] = store.pop(old_name)
    _write_all(templates_path, store)
    return True


def _read_all(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        key: value
        for key, value in data.items()
        if isinstance(key, str) and isinstance(value, dict)
    }


def _write_all(path: Path, store: dict[str, dict]) -> None:
    atomic_write_text(path, json.dumps(store, ensure_ascii=False, indent=2))
