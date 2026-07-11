from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def isolate_app_settings(monkeypatch) -> None:
    settings_path = Path.cwd() / "pytest_settings_runtime.json"
    templates_path = Path.cwd() / "pytest_templates_runtime.json"
    monkeypatch.setenv("SCIENTIFIC_IMAGE_EDITOR_SETTINGS", str(settings_path))
    monkeypatch.setenv("SCIENTIFIC_IMAGE_EDITOR_TEMPLATES", str(templates_path))
    for path in (settings_path, templates_path):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    yield
    for path in (settings_path, templates_path):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
