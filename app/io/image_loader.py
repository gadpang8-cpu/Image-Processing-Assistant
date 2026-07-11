from __future__ import annotations

from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

from app.core.image_model import ImageItem


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff"}
TIFF_EXTENSIONS = {".tif", ".tiff"}


def load_image(path: str) -> ImageItem:
    """Read an image file and record raw data only; no image processing happens here."""
    image_path = Path(path)
    suffix = image_path.suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported image format: {suffix or '<none>'}")
    if not image_path.exists():
        raise FileNotFoundError(f"Image file does not exist: {path}")

    try:
        if suffix in TIFF_EXTENSIONS:
            original_array, pil_mode = _read_tiff(image_path)
        else:
            original_array, pil_mode = _read_pillow(image_path)
    except Exception as exc:
        if isinstance(exc, (ValueError, FileNotFoundError)):
            raise
        raise RuntimeError(f"Failed to load image '{path}': {exc}") from exc

    width, height = _infer_dimensions(original_array, pil_mode)
    return ImageItem(
        path=str(image_path),
        name=image_path.name,
        original_array=original_array,
        width=width,
        height=height,
        dtype=str(original_array.dtype),
        shape=tuple(original_array.shape),
        file_format=suffix.lstrip("."),
        pil_mode=pil_mode,
    )


def _read_tiff(path: Path) -> tuple[np.ndarray, str | None]:
    try:
        return tifffile.imread(path), None
    except Exception as exc:
        if not _is_missing_imagecodecs_error(exc):
            raise
        return _read_pillow(path)


def _read_pillow(path: Path) -> tuple[np.ndarray, str]:
    with Image.open(path) as image:
        pil_mode = image.mode
        array = np.asarray(image)
    return array, pil_mode


def _is_missing_imagecodecs_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return "imagecodecs" in message and "requires" in message


def _infer_dimensions(array: np.ndarray, pil_mode: str | None = None) -> tuple[int, int]:
    if array.ndim < 2:
        raise ValueError(f"Unsupported image array shape: {array.shape}")

    if array.ndim >= 3 and _is_channel_last_array(array, pil_mode):
        height = int(array.shape[-3])
        width = int(array.shape[-2])
    else:
        height = int(array.shape[-2])
        width = int(array.shape[-1])

    return width, height


def _is_channel_last_array(array: np.ndarray, pil_mode: str | None) -> bool:
    if array.shape[-1] not in {1, 2, 3, 4}:
        return False
    if pil_mode in {"RGB", "RGBA", "CMYK", "LA"}:
        return True
    # For TIFF/numpy arrays without PIL mode, a small leading dimension is more
    # likely to be stack/page count than image height.
    return array.shape[-3] > 4
