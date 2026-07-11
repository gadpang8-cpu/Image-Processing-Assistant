from __future__ import annotations

import numpy as np
import tifffile
from PIL import Image

from app.core.image_model import ImageItem, MontageConfig, ScaleBarConfig
from app.core.montage import create_montage
from app.core.preview_renderer import render_preview_image
from app.core.scale_bar import draw_scale_bar
from app.io.image_loader import load_image


def test_preview_renderer_does_not_modify_original_array(tmp_path) -> None:
    path = tmp_path / "sample16.tif"
    data = (np.arange(100, dtype=np.uint16).reshape(10, 10) * 50)
    tifffile.imwrite(path, data)
    item = load_image(str(path))
    before = item.original_array.copy()

    render_preview_image(item)

    np.testing.assert_array_equal(item.original_array, before)


def test_preview_renderer_returns_pil_image(tmp_path) -> None:
    path = tmp_path / "sample16.tif"
    data = np.arange(100, dtype=np.uint16).reshape(10, 10)
    tifffile.imwrite(path, data)
    item = load_image(str(path))

    preview = render_preview_image(item)

    assert isinstance(preview, Image.Image)


def test_preview_renderer_preserves_singleton_spatial_width() -> None:
    data = np.zeros((10, 1, 3), dtype=np.uint8)
    item = ImageItem(
        path="sample.png",
        name="sample.png",
        original_array=data,
        width=1,
        height=10,
        dtype="uint8",
        shape=data.shape,
        file_format="png",
        pil_mode="RGB",
    )

    preview = render_preview_image(item)

    assert preview.size == (1, 10)


def test_scale_bar_does_not_modify_original_array(tmp_path) -> None:
    path = tmp_path / "sample16.tif"
    data = np.arange(100, dtype=np.uint16).reshape(10, 10)
    tifffile.imwrite(path, data)
    item = load_image(str(path))
    before = item.original_array.copy()

    preview = render_preview_image(item)
    draw_scale_bar(
        preview,
        ScaleBarConfig(
            length_value=2,
            length_unit="um",
            calibration_length_value=1,
            calibration_length_unit="um",
            calibration_pixels=1,
            margin_px=1,
            show_text=False,
        ),
    )

    np.testing.assert_array_equal(item.original_array, before)


def test_montage_does_not_modify_original_arrays(tmp_path) -> None:
    items = []
    before_arrays = []
    for index in range(3):
        path = tmp_path / f"sample_{index}.tif"
        data = np.full((10, 10), index * 100, dtype=np.uint16)
        tifffile.imwrite(path, data)
        item = load_image(str(path))
        items.append(item)
        before_arrays.append(item.original_array.copy())

    previews = [render_preview_image(item) for item in items]
    create_montage(
        previews,
        MontageConfig(rows=2, columns=2, cell_width=20, cell_height=20, show_labels=False),
    )

    for item, before in zip(items, before_arrays):
        np.testing.assert_array_equal(item.original_array, before)
