from __future__ import annotations

from dataclasses import fields

import numpy as np
import pytest
import tifffile
from PIL import Image

import app.io.image_loader as image_loader
from app.io.image_loader import load_image


def test_load_png_preserves_dtype(tmp_path) -> None:
    path = tmp_path / "sample.png"
    data = np.zeros((20, 10, 3), dtype=np.uint8)
    data[..., 0] = 12
    data[..., 1] = 34
    data[..., 2] = 56
    Image.fromarray(data).save(path)

    item = load_image(str(path))

    assert item.name == "sample.png"
    assert item.width == 10
    assert item.height == 20
    assert item.dtype == "uint8"
    assert item.shape == data.shape
    assert item.file_format == "png"
    assert item.pil_mode == "RGB"
    assert item.original_array.dtype == np.uint8
    assert item.original_array.shape == data.shape
    np.testing.assert_array_equal(item.original_array, data)


def test_load_jpeg_preserves_read_dtype_and_shape(tmp_path) -> None:
    path = tmp_path / "sample.jpeg"
    data = np.full((12, 8, 3), 127, dtype=np.uint8)
    Image.fromarray(data).save(path)

    item = load_image(str(path))

    assert item.width == 8
    assert item.height == 12
    assert item.original_array.dtype == np.uint8
    assert item.original_array.shape == data.shape
    assert item.file_format == "jpeg"
    assert item.pil_mode == "RGB"


def test_load_tiff_uint16_preserves_dtype(tmp_path) -> None:
    path = tmp_path / "sample16.tiff"
    data = (np.arange(100, dtype=np.uint16).reshape(10, 10) * 100)
    tifffile.imwrite(path, data)

    item = load_image(str(path))

    assert item.width == 10
    assert item.height == 10
    assert item.dtype == "uint16"
    assert item.shape == data.shape
    assert item.file_format == "tiff"
    assert item.pil_mode is None
    assert item.original_array.dtype == np.uint16
    assert item.original_array.min() == data.min()
    assert item.original_array.max() == data.max()
    np.testing.assert_array_equal(item.original_array, data)


def test_load_tiff_float_preserves_dtype(tmp_path) -> None:
    path = tmp_path / "sample_float.tif"
    data = np.linspace(-1.5, 2.5, 100, dtype=np.float32).reshape(10, 10)
    tifffile.imwrite(path, data)

    item = load_image(str(path))

    assert item.original_array.dtype == np.float32
    assert item.dtype == "float32"
    assert item.shape == data.shape
    np.testing.assert_allclose(item.original_array, data)


def test_narrow_three_dimensional_tiff_shape_is_treated_as_stack() -> None:
    array = np.zeros((2, 10, 4), dtype=np.uint8)

    assert image_loader._infer_dimensions(array, pil_mode=None) == (4, 10)


def test_lzw_tiff_missing_imagecodecs_falls_back_to_pillow(tmp_path, monkeypatch) -> None:
    path = tmp_path / "compressed_lzw.tif"
    data = np.full((12, 8), 47, dtype=np.uint8)
    Image.fromarray(data).save(path)

    def raise_missing_imagecodecs(*args, **kwargs):
        raise ValueError("<COMPRESSION.LZW: 5> requires the 'imagecodecs' package")

    monkeypatch.setattr(image_loader.tifffile, "imread", raise_missing_imagecodecs)

    item = load_image(str(path))

    assert item.width == 8
    assert item.height == 12
    assert item.pil_mode == "L"
    np.testing.assert_array_equal(item.original_array, data)


def test_load_image_does_not_create_display_image(tmp_path) -> None:
    path = tmp_path / "sample.png"
    Image.new("L", (10, 10), 7).save(path)

    item = load_image(str(path))
    field_names = {field.name for field in fields(item)}

    assert "display_image" not in field_names
    assert not hasattr(item, "display_image")


def test_load_image_does_not_call_render_preview_image(tmp_path, monkeypatch) -> None:
    path = tmp_path / "sample.png"
    Image.new("L", (10, 10), 7).save(path)

    def fail_if_called(*args, **kwargs):
        raise AssertionError("render_preview_image must not be called during import")

    monkeypatch.setattr(image_loader, "render_preview_image", fail_if_called, raising=False)

    load_image(str(path))


def test_unsupported_format_raises(tmp_path) -> None:
    path = tmp_path / "sample.bmp"
    Image.new("RGB", (10, 10)).save(path)

    with pytest.raises(ValueError):
        load_image(str(path))
