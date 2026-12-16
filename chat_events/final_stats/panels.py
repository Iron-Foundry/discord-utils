"""The levels and items images of Final Stats."""

from __future__ import annotations

from PIL import Image, ImageDraw

from chat_events.final_stats.draw import (
    GAP,
    ORANGE,
    PAD,
    WIDTH,
    YELLOW,
    Art,
    canvas,
    cell_width,
    paste,
    slot,
    text,
    title,
    webp,
)
from chat_events.final_stats.model import (
    COLLECTION_LOG_SPRITE,
    TOTAL_SPRITE,
    FinalStats,
)

ITEM_COLUMNS, ITEM_H = 10, 84
ITEM_W = cell_width(ITEM_COLUMNS)


def levels_image(stats: FinalStats, art: Art) -> bytes:
    columns, cell_h = 6, 80
    cell_w = cell_width(columns)
    rows = -(-len(stats.skills) // columns) + 1
    width = WIDTH
    picture, draw = canvas(width, 70 + rows * (cell_h + GAP) + PAD)
    top = title(draw, width, "Levels")
    for index, skill in enumerate(stats.skills):
        x = PAD + (index % columns) * (cell_w + GAP)
        y = top + (index // columns) * (cell_h + GAP)
        slot(draw, (x, y, x + cell_w - 1, y + cell_h - 1))
        sprite = ("sprites", skill.sprite_id) if skill.sprite_id else None
        paste(picture, art, sprite, (x + 4, y + 6))
        text(draw, (x + cell_w - 10, y + 8), f"{skill.level}", YELLOW, "ra")
        text(draw, (x + cell_w - 8, y + cell_h - 10), f"{skill.xp:,}", ORANGE, "rd", 16)
    y = top + (rows - 1) * (cell_h + GAP)
    slot(draw, (PAD, y, width - PAD - 1, y + cell_h - 1))
    paste(picture, art, ("sprites", TOTAL_SPRITE), (PAD + 8, y + 14))
    text(draw, (PAD + 72, y + 8), f"Total level: {stats.total_level:,}", YELLOW)
    text(draw, (PAD + 72, y + 46), f"Total xp: {stats.total_xp:,}", ORANGE)
    return webp(picture)


def _grid_height(count: int) -> int:
    return -(-count // ITEM_COLUMNS) * (ITEM_H + GAP)


def _item_grid(
    picture: Image.Image,
    draw: ImageDraw.ImageDraw,
    art: Art,
    item_ids: list[int],
    top: int,
) -> None:
    for index, item_id in enumerate(item_ids):
        x = PAD + (index % ITEM_COLUMNS) * (ITEM_W + GAP)
        y = top + (index // ITEM_COLUMNS) * (ITEM_H + GAP)
        slot(draw, (x, y, x + ITEM_W - 1, y + ITEM_H - 1))
        icon = art.get(("items", item_id))
        if icon is not None:
            xy = (x + (ITEM_W - icon.width) // 2, y + (ITEM_H - icon.height) // 2)
            picture.alpha_composite(icon, xy)


def items_image(stats: FinalStats, art: Art) -> bytes:
    """The notable drops, then the collection log count and its rarest items."""
    width = WIDTH
    log_top = 70 + _grid_height(len(stats.notable_ids)) + 12
    has_log = stats.log_count is not None
    log_height = 64 + _grid_height(len(stats.log_ids)) if has_log else 0
    picture, draw = canvas(width, log_top + log_height + PAD)
    _item_grid(
        picture, draw, art, stats.notable_ids, title(draw, width, "Notable items")
    )
    if has_log:
        slot(draw, (PAD, log_top, width - PAD - 1, log_top + 55))
        paste(picture, art, ("sprites", COLLECTION_LOG_SPRITE), (PAD + 6, log_top + 3))
        label = f"Collection log: {stats.log_count:,}"
        text(draw, (PAD + 64, log_top + 12), label, YELLOW)
        _item_grid(picture, draw, art, stats.log_ids, log_top + 64)
    return webp(picture)
