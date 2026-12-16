"""The hardcore death message: a dark red container with the Final Stats images."""

from __future__ import annotations

import asyncio
import io
from collections.abc import Iterable

import discord
import httpx
from loguru import logger
from PIL import Image

from chat_events.event_art import item_image, sprite_image
from chat_events.event_container import EventEntry, entry_text
from chat_events.final_stats.draw import Art
from chat_events.final_stats.model import (
    COLLECTION_LOG_SPRITE,
    TOTAL_SPRITE,
    FinalStats,
)
from chat_events.final_stats.panels import items_image, levels_image
from chat_events.final_stats.panels_lists import (
    clues_image,
    combat_achievements_image,
    kill_count_chunks,
    kill_counts_image,
)

DEATH_ACCENT = discord.Colour(0x992D22)


def art_keys(stats: FinalStats) -> set[tuple[str, int]]:
    """Every OSRSClans image the Final Stats images draw."""
    sprites = {s.sprite_id for s in stats.skills if s.sprite_id}
    sprites |= {k.image_id for k in stats.kill_counts if k.image_id}
    sprites |= {t.sprite_id for t in stats.tiers or [] if t.sprite_id}
    sprites |= {TOTAL_SPRITE, COLLECTION_LOG_SPRITE}
    items = {c.image_id for c in stats.clues if c.image_id}
    items |= set(stats.notable_ids) | set(stats.log_ids)
    return {("sprites", s) for s in sprites} | {("items", i) for i in items}


async def _fetch(client: httpx.AsyncClient, key: tuple[str, int]) -> Image.Image | None:
    kind, image_id = key
    url = sprite_image(image_id) if kind == "sprites" else item_image(image_id)
    if kind == "items":
        url += "?scale=2"
    try:
        answer = await client.get(url)
        answer.raise_for_status()
    except httpx.HTTPError:
        logger.warning("Final Stats: no image at {}", url)
        return None
    return Image.open(io.BytesIO(answer.content)).convert("RGBA")


async def load_art(keys: Iterable[tuple[str, int]]) -> Art:
    keys = list(keys)
    async with httpx.AsyncClient(timeout=20.0) as client:
        found = await asyncio.gather(*(_fetch(client, key) for key in keys))
    return {key: image for key, image in zip(keys, found, strict=True) if image}


def render_images(stats: FinalStats, art: Art) -> list[tuple[str, bytes, str]]:
    """(file name, WebP bytes, alt text) of each image, in message order."""
    images = [("final-levels.webp", levels_image(stats, art), "Levels and xp")]
    for part, rows in enumerate(kill_count_chunks(stats.kill_counts), start=1):
        kc = kill_counts_image(rows, art)
        images.append((f"final-kc-{part}.webp", kc, f"Kill counts, part {part}"))
    if stats.tiers:
        ca = combat_achievements_image(stats.tiers, stats.points, art)
        images.append(("final-ca.webp", ca, "Combat achievements per tier"))
    images.append(("final-clues.webp", clues_image(stats.clues, art), "Clues"))
    images.append(("final-items.webp", items_image(stats, art), "Notable items"))
    return images


def death_view(
    entry: EventEntry, images: list[tuple[str, bytes, str]], foot: str
) -> tuple[discord.ui.LayoutView, list[discord.File]]:
    galleries = [
        discord.ui.MediaGallery(
            discord.MediaGalleryItem(f"attachment://{name}", description=alt)
        )
        for name, _data, alt in images
    ]
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(
        discord.ui.Container(
            discord.ui.TextDisplay(content=entry_text(entry)),
            *galleries,
            discord.ui.Separator(),
            discord.ui.TextDisplay(content=foot),
            accent_colour=DEATH_ACCENT,
        )
    )
    files = [discord.File(io.BytesIO(data), filename=name) for name, data, _ in images]
    return view, files
