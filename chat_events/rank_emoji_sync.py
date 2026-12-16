"""Upload a missing clan rank icon as an application emoji, from the OSRSClans sprite.

The sprite list comes through api-backend `/reference/osrs/sprite-frames`
(category `ClanRankIcons`); the image loads straight from OSRSClans at scale 2
and goes to Discord as PNG.
"""

from __future__ import annotations

import io
from collections.abc import Iterable

import discord
import httpx
from loguru import logger
from PIL import Image

from chat_events.rank_emojis import RankEmojis, emoji_name, rank_emojis

CATEGORY = "ClanRankIcons"
PAGE = 100


async def _rank_sprites(client: httpx.AsyncClient, api_url: str) -> dict[str, str]:
    """Each rank icon's emoji name mapped to its image address."""
    sprites: dict[str, str] = {}
    offset = 0
    while True:
        params = {"category": CATEGORY, "limit": PAGE, "offset": offset}
        answer = await client.get(
            f"{api_url}/reference/osrs/sprite-frames", params=params
        )
        answer.raise_for_status()
        page = answer.json()
        for frame in page["items"]:
            sprites.setdefault(emoji_name(frame["name"]), frame["webp_url"])
        if page["sprites"] < PAGE:
            return sprites
        offset += PAGE


def _scaled(url: str) -> str:
    return f"{url}{'&' if '?' in url else '?'}scale=2"


def png_bytes(image: bytes) -> bytes:
    """The image as PNG; Discord draws a WebP emoji's transparency wrongly."""
    out = io.BytesIO()
    Image.open(io.BytesIO(image)).convert("RGBA").save(out, "PNG")
    return out.getvalue()


async def _upload(
    bot: discord.Client, client: httpx.AsyncClient, name: str, url: str
) -> discord.Emoji | None:
    try:
        image = await client.get(_scaled(url))
        image.raise_for_status()
        png = png_bytes(image.content)
        return await bot.create_application_emoji(name=name, image=png)
    except Exception:
        logger.exception("Rank emoji {} not uploaded", name)
        return None


async def sync_rank_emojis(
    bot: discord.Client, api_url: str, ranks: Iterable[str]
) -> RankEmojis:
    """The rank emojis for `ranks`, uploading each one the application lacks."""
    existing = await bot.fetch_application_emojis()
    known = {emoji.name: emoji.id for emoji in existing}
    wanted = {emoji_name(rank) for rank in ranks if rank} - set(known)
    if wanted:
        async with httpx.AsyncClient(timeout=20.0) as client:
            sprites = await _rank_sprites(client, api_url)
            for name in sorted(wanted & set(sprites)):
                emoji = await _upload(bot, client, name, sprites[name])
                if emoji is not None:
                    known[emoji.name] = emoji.id
        missing = sorted(wanted - set(sprites))
        if missing:
            logger.warning("Rank emojis with no ClanRankIcons sprite: {}", missing)
    logger.info("Rank emojis ready: {}", len(known))
    return rank_emojis(known.items())
