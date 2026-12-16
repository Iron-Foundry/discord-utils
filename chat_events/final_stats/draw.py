"""Game-style drawing pieces for the Final Stats images, drawn directly at 2x game pixels.

The RuneScape fonts land on the pixel grid only at their own sizes: Bold 12 at 16 or
32 px, Quill at 32 px. Any other size renders off-grid and blurs. The look is the
bench page `previews/clan-chat/events.html`, round 4.
"""

from __future__ import annotations

import io
from collections.abc import Mapping
from functools import cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).with_name("fonts")
BODY_SIZE = 32
TITLE_SIZE = 32
PAD, GAP = 16, 4
WIDTH = 1260
# Discord shows a gallery image at full width only while its height stays under
# about 0.62 of its width; a taller image shrinks until it fits that height.
MAX_HEIGHT = int(WIDTH * 0.6)

PANEL = (62, 53, 41)
PANEL_DARK = (43, 37, 29)
SLOT = (54, 47, 37)
SLOT_EDGE_LIGHT = (87, 78, 64)
SLOT_EDGE_DARK = (25, 21, 16)
FRAME_OUTER = (16, 13, 10)
FRAME_INNER = (110, 98, 80)
YELLOW = (255, 255, 0)
ORANGE = (255, 152, 31)
WHITE = (255, 255, 255)
GREY = (150, 140, 124)
SHADOW = (0, 0, 0)

Colour = tuple[int, int, int]
Art = Mapping[tuple[str, int], Image.Image]


@cache
def font(
    name: str = "RuneScape-Bold-12.otf", size: int = BODY_SIZE
) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def paste(
    picture: Image.Image, art: Art, key: tuple[str, int] | None, xy: tuple[int, int]
) -> None:
    """Draw the OSRSClans image at xy; a missing image leaves the slot empty."""
    found = art.get(key) if key else None
    if found is not None:
        picture.alpha_composite(found, xy)


def cell_width(columns: int, gap: int = GAP) -> int:
    """The width of one of `columns` cells across the shared image width."""
    return (WIDTH - PAD * 2 - (columns - 1) * gap) // columns


def canvas(width: int, height: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    picture = Image.new("RGBA", (width, height), PANEL)
    draw = ImageDraw.Draw(picture)
    draw.fontmode = "1"
    for inset, colour in ((0, FRAME_OUTER), (2, FRAME_INNER), (4, FRAME_OUTER)):
        box = (inset, inset, width - 1 - inset, height - 1 - inset)
        draw.rectangle(box, outline=colour, width=2)
    return picture, draw


def slot(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int]) -> None:
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=SLOT)
    draw.rectangle((x0, y0, x1, y0 + 1), fill=SLOT_EDGE_DARK)
    draw.rectangle((x0, y0, x0 + 1, y1), fill=SLOT_EDGE_DARK)
    draw.rectangle((x0, y1 - 1, x1, y1), fill=SLOT_EDGE_LIGHT)
    draw.rectangle((x1 - 1, y0, x1, y1), fill=SLOT_EDGE_LIGHT)


def text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    value: str,
    colour: Colour,
    anchor: str = "la",
    size: int = BODY_SIZE,
) -> None:
    x, y = xy
    offset = size // 16
    face = font(size=size)
    draw.text((x + offset, y + offset), value, font=face, fill=SHADOW, anchor=anchor)
    draw.text((x, y), value, font=face, fill=colour, anchor=anchor)


def title(draw: ImageDraw.ImageDraw, width: int, value: str) -> int:
    """Draw the Quill title and its rule; return the top of the content below it."""
    quill = font("RuneScape-Quill.otf", TITLE_SIZE)
    draw.text((width // 2 + 2, 14), value, font=quill, fill=SHADOW, anchor="ma")
    draw.text((width // 2, 12), value, font=quill, fill=ORANGE, anchor="ma")
    draw.rectangle((16, 56, width - 17, 57), fill=PANEL_DARK)
    draw.rectangle((16, 58, width - 17, 59), fill=FRAME_INNER)
    return 70


def fitted(name: str, room: float) -> str:
    if font().getlength(name) <= room:
        return name
    while name and font().getlength(name + "..") > room:
        name = name[:-1]
    return name.rstrip() + ".."


def webp(picture: Image.Image) -> bytes:
    out = io.BytesIO()
    picture.save(out, "WEBP", lossless=True)
    return out.getvalue()
