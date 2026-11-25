"""Answer the !kc, !level, !lvl, !total and !clues commands typed in clan chat."""

from __future__ import annotations

from typing import Any

import discord
import httpx
from loguru import logger

from chat_events.broadcast_text import clean_text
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


async def answer_chat_command(
    data: dict[str, Any], channel: discord.TextChannel | discord.Thread
) -> bool:
    """Post the answer to a chat command and return True when the chat was one."""
    parts = data.get("raw_message", "").strip().split(None, 1)
    if not parts:
        return False
    cmd = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    if cmd == "!total":
        cmd, arg = "!level", "overall"
    elif cmd not in _COMMANDS or not arg:
        return False

    rsn = clean_text(data.get("player_name", ""))
    if not rsn:
        return False
    player = await fetch_wom_player(rsn)
    if cmd == "!kc":
        embed = kc_embed(rsn, arg, player)
    elif cmd == "!clues":
        embed = clue_embed(rsn, arg, player)
    else:
        embed = level_embed(rsn, arg, player)
    await channel.send(embed=embed)
    return True
