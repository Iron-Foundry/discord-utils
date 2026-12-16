"""The relay's Components V2 containers: their lines, when a new one opens, and their view.

The game chat container is L3 Accent and foot, and the Discord to game container
is D2 Tight (`previews/clan-chat/clan-chat.html`, `bridge.html`). A layout message
holds at most 4000 characters across its text displays
(discord.py `discord/ui/view.py:891-898`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import discord
from discord.utils import escape_markdown, escape_mentions

MAX_LINES = 25
MAX_AGE_SECONDS = 60
MAX_CHARACTERS = 3900
GAME_ACCENT = discord.Colour(0xF0B232)
DISCORD_ACCENT = discord.Colour(0x5865F2)
LOGO_FILE = "discord_to_osrs.webp"


@dataclass
class OpenContainer[T]:
    """The entries of the container a relay stream edits, and when it opened."""

    started_at: float
    lines: list[T] = field(default_factory=list)


def relay_line(rank_markup: str, rsn: str, text: str) -> str:
    """`<rank icon> **RSN**: text`, with the member's text unable to format or ping."""
    safe_rsn = escape_markdown(rsn)
    safe_text = escape_mentions(escape_markdown(text))
    return f"{rank_markup}**{safe_rsn}**: {safe_text}"


def needs_new(open_one: OpenContainer[str] | None, now: float, line: str) -> bool:
    """True when the line must start a new container: none open, full, or a minute old."""
    if open_one is None:
        return True
    characters = sum(len(existing) + 1 for existing in open_one.lines) + len(line)
    return (
        len(open_one.lines) >= MAX_LINES
        or now - open_one.started_at >= MAX_AGE_SECONDS
        or characters > MAX_CHARACTERS
    )


def foot[T](open_one: OpenContainer[T], noun_one: str = "message") -> str:
    count = len(open_one.lines)
    noun = noun_one if count == 1 else f"{noun_one}s"
    return f"-# {count} {noun} · <t:{int(open_one.started_at)}:t>"


def game_chat_view(open_one: OpenContainer[str]) -> discord.ui.LayoutView:
    """L3: the lines, a separator and the foot, with the clan gold accent."""
    children: list[discord.ui.Item[Any]] = [
        discord.ui.TextDisplay(content="\n".join(open_one.lines)),
        discord.ui.Separator(),
        discord.ui.TextDisplay(content=foot(open_one)),
    ]
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(discord.ui.Container(*children, accent_colour=GAME_ACCENT))
    return view


def discord_chat_view(open_one: OpenContainer[str]) -> discord.ui.LayoutView:
    """D2 Tight: the lines beside the Discord to OSRS logo, then the foot, in blurple."""
    section = discord.ui.Section(
        discord.ui.TextDisplay(content="\n".join(open_one.lines)),
        accessory=discord.ui.Thumbnail(
            f"attachment://{LOGO_FILE}", description="Discord to Old School RuneScape"
        ),
    )
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(
        discord.ui.Container(
            section,
            discord.ui.TextDisplay(content=foot(open_one)),
            accent_colour=DISCORD_ACCENT,
        )
    )
    return view
