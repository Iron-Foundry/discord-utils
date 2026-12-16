"""Answer the !kc, !level, !lvl, !total and !clues commands typed in clan chat."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import discord
import httpx
from loguru import logger

from chat_events.broadcast_text import clean_text
from chat_events.metric_names import MetricIndex
from chat_events.wom_embeds import clue_embed, kc_embed, level_embed

_WOM_BASE = "https://api.wiseoldman.net/v2"
_WOM_HEADERS = {"User-Agent": "IronFoundry/1.0"}
_COMMANDS = ("!kc", "!level", "!lvl", "!clues")


async def fetch_wom_player(rsn: str) -> dict[str, Any] | None:
    """Return the WiseOldMan player, or None on a 404 or an error."""
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{_WOM_BASE}/players/{rsn}", headers=_WOM_HEADERS)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()
    except Exception:
        logger.exception("ChatEventsService: WOM fetch failed for {}", rsn)
        return None


def chat_command(data: dict[str, Any]) -> tuple[str, str, str] | None:
    """(command, argument, rsn) when a chat line is a command, else None."""
    parts = data.get("raw_message", "").strip().split(None, 1)
    if not parts:
        return None
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if cmd == "!total":
        cmd, arg = "!level", "overall"
    elif cmd not in _COMMANDS or not arg:
        return None
    rsn = clean_text(data.get("player_name", ""))
    return (cmd, arg, rsn) if rsn else None


async def answer_chat_command(
    command: tuple[str, str, str],
    channel: discord.TextChannel | discord.Thread,
    load_names: Callable[[], Awaitable[MetricIndex]],
) -> None:
    """Post the answer to a chat command found by `chat_command`."""
    cmd, arg, rsn = command
    player = await fetch_wom_player(rsn)
    names = await load_names()
    if cmd == "!kc":
        embed = kc_embed(rsn, arg, player, names)
    elif cmd == "!clues":
        embed = clue_embed(rsn, arg, player, names)
    else:
        embed = level_embed(rsn, arg, player, names)
    await channel.send(embed=embed)
