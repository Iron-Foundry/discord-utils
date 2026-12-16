"""Gather a dead hardcore member's Final Stats, draw them, and post the message."""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import quote

import discord
import httpx

from chat_events.chat_commands import fetch_wom_player
from chat_events.event_art import ArtLookup
from chat_events.event_container import EventEntry
from chat_events.final_stats.collect import final_stats
from chat_events.final_stats.message import (
    art_keys,
    death_view,
    load_art,
    render_images,
)
from chat_events.metric_names import MetricIndex

BOSS_CATEGORY = "IconBoss25x25"


class FinalStatsError(Exception):
    """A source of the Final Stats did not answer."""


async def _api_json(api_url: str, path: str, params: dict[str, Any] | None) -> Any:
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            answer = await client.get(f"{api_url}{path}", params=params)
            answer.raise_for_status()
    except httpx.HTTPError as exc:
        raise FinalStatsError(f"api-backend {path} failed") from exc
    return answer.json()


async def boss_sprites(api_url: str) -> dict[str, int]:
    params = {"category": BOSS_CATEGORY, "limit": 100}
    page = await _api_json(api_url, "/reference/osrs/sprite-frames", params)
    return {f["name"]: f["sprite_id"] for f in page["items"] if f["frame_index"] == 0}


async def post_final_stats(
    channel: discord.abc.Messageable,
    entry: EventEntry,
    rsn: str,
    api_url: str,
    art: ArtLookup,
    load_names: Callable[[], Awaitable[MetricIndex]],
) -> None:
    """Raises FinalStatsError when Wise Old Man or api-backend does not answer."""
    player = await fetch_wom_player(rsn)
    if player is None:
        raise FinalStatsError(f"Wise Old Man has no player {rsn}")
    facts = await _api_json(api_url, f"/clansocket/final-stats/{quote(rsn)}", None)
    stats = final_stats(
        player,
        await load_names(),
        await boss_sprites(api_url),
        facts,
        await art.item_ids(),
    )
    images = await asyncio.to_thread(
        render_images, stats, await load_art(art_keys(stats))
    )
    foot = f"-# <t:{int(time.time()) // 60 * 60}:t>"
    view, files = death_view(entry, images, foot)
    await channel.send(
        view=view, files=files, allowed_mentions=discord.AllowedMentions.none()
    )
