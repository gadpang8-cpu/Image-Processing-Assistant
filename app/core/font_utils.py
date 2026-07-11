from __future__ import annotations

from pathlib import Path

from PIL import ImageFont


TIMES_REGULAR_CANDIDATES = [
    "Times New Roman.ttf",
    "times.ttf",
    "timesnewroman.ttf",
    "C:/Windows/Fonts/times.ttf",
    "C:/Windows/Fonts/timesnewroman.ttf",
    "C:/Windows/Fonts/Times New Roman.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
    "/Library/Fonts/Times New Roman.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman.ttf",
]
TIMES_BOLD_CANDIDATES = [
    "Times New Roman Bold.ttf",
    "timesbd.ttf",
    "timesnewromanbold.ttf",
    "C:/Windows/Fonts/timesbd.ttf",
    "C:/Windows/Fonts/timesnewromanbold.ttf",
    "C:/Windows/Fonts/Times New Roman Bold.ttf",
    "/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf",
    "/Library/Fonts/Times New Roman Bold.ttf",
    "/usr/share/fonts/truetype/msttcorefonts/Times_New_Roman_Bold.ttf",
]
SERIF_REGULAR_FALLBACKS = [
    "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "LiberationSerif-Regular.ttf",
    "DejaVuSerif.ttf",
    "Georgia.ttf",
    "C:/Windows/Fonts/georgia.ttf",
]
SERIF_BOLD_FALLBACKS = [
    "/usr/share/fonts/truetype/liberation2/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "LiberationSerif-Bold.ttf",
    "DejaVuSerif-Bold.ttf",
    "Georgia Bold.ttf",
    "C:/Windows/Fonts/georgiab.ttf",
]


def load_serif_font(
    font_size_px: int,
    font_family: str = "Times New Roman",
    bold: bool = False,
) -> ImageFont.ImageFont:
    """Load Times New Roman or a compatible serif fallback without failing the app."""
    for candidate in _font_candidates(font_family, bold):
        try:
            if "/" in candidate or "\\" in candidate:
                if not Path(candidate).exists():
                    continue
            return ImageFont.truetype(candidate, size=font_size_px)
        except OSError:
            continue

    try:
        return ImageFont.load_default(size=font_size_px)
    except TypeError:
        return ImageFont.load_default()


def _font_candidates(font_family: str, bold: bool) -> list[str]:
    family = font_family.strip() or "Times New Roman"
    family_candidates = []
    if family.lower() != "times new roman":
        compact_family = family.replace(" ", "")
        family_candidates.extend(
            [
                f"{family} Bold.ttf" if bold else f"{family}.ttf",
                f"{compact_family}Bold.ttf" if bold else f"{compact_family}.ttf",
            ]
        )

    times_candidates = TIMES_BOLD_CANDIDATES if bold else TIMES_REGULAR_CANDIDATES
    fallback_candidates = SERIF_BOLD_FALLBACKS if bold else SERIF_REGULAR_FALLBACKS
    return family_candidates + times_candidates + fallback_candidates
