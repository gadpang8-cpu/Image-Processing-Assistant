from __future__ import annotations

from pathlib import Path

from PIL import Image


JPEG_EXTENSIONS = {".jpg", ".jpeg"}
TIFF_EXTENSIONS = {".tif", ".tiff"}


def export_image(
    image: Image.Image,
    output_path: str,
    dpi: int | tuple[int, int] | None = None,
) -> None:
    path = Path(output_path)
    suffix = path.suffix.lower()
    save_kwargs = {}
    if dpi is not None:
        save_kwargs["dpi"] = _normalize_dpi(dpi)

    if suffix == ".png":
        image.save(path, format="PNG", **save_kwargs)
        return
    if suffix in JPEG_EXTENSIONS:
        _prepare_jpeg_image(image).save(path, format="JPEG", quality=95, **save_kwargs)
        return
    if suffix in TIFF_EXTENSIONS:
        image.save(path, format="TIFF", **save_kwargs)
        return
    raise ValueError(f"Unsupported export format: {suffix or '<none>'}")


def _prepare_jpeg_image(image: Image.Image) -> Image.Image:
    if image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        background.alpha_composite(rgba)
        return background.convert("RGB")
    return image.convert("RGB")


def _normalize_dpi(dpi: int | tuple[int, int]) -> tuple[int, int]:
    if isinstance(dpi, tuple):
        if len(dpi) != 2:
            raise ValueError("DPI tuple must contain x and y values.")
        x_dpi, y_dpi = dpi
    else:
        x_dpi = y_dpi = dpi

    if x_dpi <= 0 or y_dpi <= 0:
        raise ValueError("DPI must be greater than 0.")
    return int(x_dpi), int(y_dpi)
