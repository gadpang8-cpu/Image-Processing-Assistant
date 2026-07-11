from __future__ import annotations

import pytest
from PIL import Image

from app.core.export import export_image


def test_export_png(tmp_path) -> None:
    path = tmp_path / "out.png"

    export_image(Image.new("RGB", (10, 10)), str(path))

    assert path.exists()


def test_export_png_writes_dpi_metadata(tmp_path) -> None:
    path = tmp_path / "out_300.png"

    export_image(Image.new("RGB", (10, 10)), str(path), dpi=300)

    with Image.open(path) as exported:
        dpi = exported.info.get("dpi")
    assert dpi is not None
    assert abs(dpi[0] - 300) < 0.2
    assert abs(dpi[1] - 300) < 0.2


def test_export_tiff(tmp_path) -> None:
    path = tmp_path / "out.tif"

    export_image(Image.new("RGB", (10, 10)), str(path))

    assert path.exists()


def test_export_jpeg_with_dpi_is_readable(tmp_path) -> None:
    path = tmp_path / "out.jpg"

    export_image(Image.new("RGBA", (10, 10), (255, 0, 0, 128)), str(path), dpi=300)

    with Image.open(path) as exported:
        assert exported.size == (10, 10)
        assert exported.format == "JPEG"
        dpi = exported.info.get("dpi")
    assert dpi == (300, 300)


def test_export_jpeg_flattens_transparency_on_white(tmp_path) -> None:
    path = tmp_path / "transparent.jpg"

    export_image(Image.new("RGBA", (1, 1), (255, 0, 0, 0)), str(path))

    with Image.open(path) as exported:
        pixel = exported.getpixel((0, 0))
    assert all(channel > 245 for channel in pixel)


def test_export_tiff_with_dpi_is_readable(tmp_path) -> None:
    path = tmp_path / "out_300.tif"

    export_image(Image.new("RGB", (10, 10)), str(path), dpi=300)

    with Image.open(path) as exported:
        assert exported.size == (10, 10)
        assert exported.format == "TIFF"


def test_export_unsupported_format_raises(tmp_path) -> None:
    path = tmp_path / "out.bmp"

    with pytest.raises(ValueError):
        export_image(Image.new("RGB", (10, 10)), str(path))


@pytest.mark.parametrize("dpi", [0, -300, (300, 0), (0, 300)])
def test_export_invalid_dpi_raises(tmp_path, dpi) -> None:
    path = tmp_path / "out.png"

    with pytest.raises(ValueError):
        export_image(Image.new("RGB", (10, 10)), str(path), dpi=dpi)
