from __future__ import annotations

from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont


@dataclass(frozen=True)
class BBox:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top

    def translated(self, dx: int, dy: int) -> BBox:
        return BBox(self.left + dx, self.top + dy, self.right + dx, self.bottom + dy)

    def as_tuple(self) -> tuple[int, int, int, int]:
        return (self.left, self.top, self.right, self.bottom)


def clamp(value: int, lower: int, upper: int) -> int:
    return max(lower, min(value, upper))


def draw_rect(bbox: BBox | tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    if isinstance(bbox, BBox):
        left, top, right, bottom = bbox.as_tuple()
    else:
        left, top, right, bottom = bbox
    return (left, top, right - 1, bottom - 1)


def measure_text_bbox(label_text: str, font: ImageFont.ImageFont) -> tuple[int, int, int, int]:
    probe = Image.new("L", (1, 1))
    draw = ImageDraw.Draw(probe)
    return draw.textbbox((0, 0), label_text, font=font)


def place_anchor(
    container: BBox,
    anchor_width: int,
    anchor_height: int,
    position: str,
    margins: tuple[int, int, int, int],
) -> BBox:
    margin_left, margin_right, margin_top, margin_bottom = margins
    if position.endswith("right"):
        left = container.right - margin_right - anchor_width
    else:
        left = container.left + margin_left

    if position.startswith("bottom"):
        top = container.bottom - margin_bottom - anchor_height
    else:
        top = container.top + margin_top

    left = clamp(left, container.left, container.right - anchor_width)
    top = clamp(top, container.top, container.bottom - anchor_height)
    return BBox(left, top, left + anchor_width, top + anchor_height)
