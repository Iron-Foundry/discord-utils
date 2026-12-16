"""The kill count, combat achievement and clue images of Final Stats."""

from __future__ import annotations

from PIL import ImageDraw

from chat_events.final_stats.draw import (
    GAP,
    GREY,
    MAX_HEIGHT,
    ORANGE,
    PAD,
    WHITE,
    WIDTH,
    YELLOW,
    Art,
    canvas,
    cell_width,
    fitted,
    font,
    paste,
    slot,
    text,
    title,
    webp,
)
from chat_events.final_stats.model import CountRow, TierRow

BAR_EMPTY = (40, 10, 10)
BAR_FULL = (13, 160, 13)
BAR_PART = (220, 140, 20)


KC_COLUMNS, KC_ROW = 3, 54
KC_ROWS = (MAX_HEIGHT - 70 - PAD) // KC_ROW


def kill_count_chunks(rows_in: list[CountRow]) -> list[list[CountRow]]:
    """The kill counts split so each image stays under Discord's height cap."""
    size = KC_COLUMNS * KC_ROWS
    return [rows_in[i : i + size] for i in range(0, len(rows_in), size)] or [[]]


def kill_counts_image(rows_in: list[CountRow], art: Art) -> bytes:
    columns, row_h = KC_COLUMNS, KC_ROW
    col_w = cell_width(columns, GAP * 2)
    rows = max(1, -(-len(rows_in) // columns))
    width = WIDTH
    picture, draw = canvas(width, 70 + rows * row_h + PAD)
    top = title(draw, width, "Kill counts")
    for index, row in enumerate(rows_in):
        x = PAD + (index // rows) * (col_w + GAP * 2)
        y = top + (index % rows) * row_h
        slot(draw, (x, y, x + col_w - 1, y + row_h - GAP))
        sprite = ("sprites", row.image_id) if row.image_id else None
        paste(picture, art, sprite, (x + 2, y))
        number = f"{row.count:,}"
        room = col_w - 80 - font().getlength(number)
        text(
            draw, (x + 60, y + 10), fitted(row.name, room), WHITE if row.count else GREY
        )
        text(
            draw, (x + col_w - 10, y + 10), number, YELLOW if row.count else GREY, "ra"
        )
    return webp(picture)


def _bar(draw: ImageDraw.ImageDraw, x: int, y: int, width: int, tier: TierRow) -> None:
    draw.rectangle((x, y, x + width - 1, y + 15), fill=BAR_EMPTY, outline=(0, 0, 0))
    filled = round(width * tier.done / tier.total) if tier.total else 0
    if filled > 2:
        colour = BAR_FULL if tier.done == tier.total else BAR_PART
        draw.rectangle((x + 1, y + 1, x + filled - 2, y + 14), fill=colour)


def combat_achievements_image(tiers: list[TierRow], points: int, art: Art) -> bytes:
    width, row_h, bar_w = WIDTH, 64, 700
    picture, draw = canvas(width, 70 + len(tiers) * row_h + 80 + PAD)
    top = title(draw, width, "Combat Achievements")
    for index, tier in enumerate(tiers):
        y = top + index * row_h
        slot(draw, (PAD, y, width - PAD - 1, y + row_h - GAP - 1))
        sprite = ("sprites", tier.sprite_id) if tier.sprite_id else None
        paste(picture, art, sprite, (PAD + 6, y + (row_h - GAP - 64) // 2))
        text(draw, (PAD + 80, y + 14), tier.tier, ORANGE)
        _bar(draw, width - PAD - 16 - bar_w, y + 34, bar_w, tier)
        done = f"{tier.done} / {tier.total}"
        text(draw, (width - PAD - 16, y + 4), done, YELLOW if tier.done else GREY, "ra")
    y = top + len(tiers) * row_h
    slot(draw, (PAD, y, width - PAD - 1, y + 79))
    tasks = f"Tasks: {sum(t.done for t in tiers):,} / {sum(t.total for t in tiers):,}"
    text(draw, (width // 2, y + 6), tasks, YELLOW, "ma")
    text(draw, (width // 2, y + 42), f"Points: {points:,}", ORANGE, "ma")
    return webp(picture)


def clues_image(clues: list[CountRow], art: Art) -> bytes:
    columns, cell_h = 6, 128
    cell_w = cell_width(columns)
    rows = max(1, -(-len(clues) // columns))
    width = WIDTH
    picture, draw = canvas(width, 70 + rows * (cell_h + GAP) + 80 + PAD)
    top = title(draw, width, "Clues")
    for index, clue in enumerate(clues):
        x = PAD + (index % columns) * (cell_w + GAP)
        y = top + (index // columns) * (cell_h + GAP)
        slot(draw, (x, y, x + cell_w - 1, y + cell_h - 1))
        casket = art.get(("items", clue.image_id)) if clue.image_id else None
        if casket is not None:
            picture.alpha_composite(casket, (x + (cell_w - casket.width) // 2, y + 4))
        text(draw, (x + cell_w // 2, y + 74), clue.name, ORANGE, "ma", size=16)
        text(draw, (x + cell_w // 2, y + 92), f"{clue.count:,}", YELLOW, "ma")
    y = top + rows * (cell_h + GAP)
    slot(draw, (PAD, y, width - PAD - 1, y + 79))
    total = f"Total clues: {sum(c.count for c in clues):,}"
    text(draw, (width // 2, y + 24), total, YELLOW, "ma")
    return webp(picture)
