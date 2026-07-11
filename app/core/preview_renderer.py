from __future__ import annotations

import numpy as np
from PIL import Image

from app.core.image_model import ImageItem


def render_preview_image(image_item: ImageItem) -> Image.Image:
    """Create a display-only preview for the GUI without mutating original image data."""
    preview_array = _select_preview_array(image_item.original_array, image_item.pil_mode)
    return _array_to_preview_image(preview_array, image_item.pil_mode)


def _select_preview_array(array: np.ndarray, pil_mode: str | None = None) -> np.ndarray:
    selected = np.asarray(array)

    if selected.ndim < 2:
        raise ValueError(f"Cannot preview image array with shape: {array.shape}")

    while selected.ndim > 3:
        selected = selected[0]

    if selected.ndim == 2:
        return selected

    if _pil_mode_is_channel_last(pil_mode) and selected.shape[-1] in {1, 2, 3, 4}:
        return selected[..., 0] if selected.shape[-1] in {1, 2} else selected

    if _has_explicit_channel_last_shape(selected):
        return selected[..., 0] if selected.shape[-1] == 1 else selected

    if _looks_like_channel_last(selected):
        if selected.shape[-1] >= 3:
            return selected[..., :3]
        return selected[..., 0]

    if _looks_like_channel_first(selected):
        channels = selected[:3]
        if channels.shape[0] >= 3:
            return np.moveaxis(channels, 0, -1)
        return selected[0]

    return selected[0]


def _array_to_preview_image(array: np.ndarray, pil_mode: str | None) -> Image.Image:
    selected = np.asarray(array)
    if selected.dtype == np.uint8:
        display_array = np.array(selected, copy=True)
    else:
        display_array = _normalize_to_uint8(selected)

    if display_array.ndim == 2:
        return Image.fromarray(display_array)

    if display_array.ndim == 3 and display_array.shape[-1] == 3:
        return Image.fromarray(display_array)

    if display_array.ndim == 3 and display_array.shape[-1] == 4:
        if pil_mode == "CMYK":
            return Image.fromarray(display_array, mode="CMYK").convert("RGB")
        return Image.fromarray(display_array)

    raise ValueError(f"Cannot preview image array with shape: {array.shape}")


def _normalize_to_uint8(array: np.ndarray) -> np.ndarray:
    data = np.asarray(array)
    if np.issubdtype(data.dtype, np.floating):
        finite_mask = np.isfinite(data)
        if not finite_mask.any():
            return np.zeros(data.shape, dtype=np.uint8)
        finite_values = data[finite_mask]
        min_value = float(finite_values.min())
        max_value = float(finite_values.max())
        working = np.nan_to_num(
            data.astype(np.float64, copy=True),
            nan=min_value,
            posinf=max_value,
            neginf=min_value,
        )
    else:
        min_value = float(data.min())
        max_value = float(data.max())
        working = data.astype(np.float64, copy=True)

    if max_value == min_value:
        return np.zeros(data.shape, dtype=np.uint8)

    normalized = (working - min_value) / (max_value - min_value)
    return np.clip(normalized * 255, 0, 255).astype(np.uint8)


def _looks_like_channel_last(array: np.ndarray) -> bool:
    return array.ndim == 3 and array.shape[-1] <= 16 and array.shape[0] > 16 and array.shape[1] > 16


def _looks_like_channel_first(array: np.ndarray) -> bool:
    return array.ndim == 3 and array.shape[0] <= 16 and array.shape[1] > 16 and array.shape[2] > 16


def _pil_mode_is_channel_last(pil_mode: str | None) -> bool:
    return pil_mode in {"RGB", "RGBA", "CMYK", "LA"}


def _has_explicit_channel_last_shape(array: np.ndarray) -> bool:
    if array.ndim != 3 or array.shape[-1] not in {1, 3, 4}:
        return False
    # Small leading dimensions usually mean a grayscale stack, not a tiny RGBA image.
    return array.shape[0] > 4 or array.shape[1] <= 4
