"""E1 grouped: the clan events of one minute in one gold container, split at Discord's caps.

A layout message holds at most 40 components, counted recursively, and 4000
characters across its text displays (discord.py `discord/ui/view.py:846-898`,
`discord/ui/section.py:107,131`). An event with art is a Section of 3, one
without is a TextDisplay of 1, a scroll adds a MediaGallery of 1, each separator
is 1, and the container with its foot is 3.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import discord
from discord.utils import escape_markdown

from chat_events.relay_container import (
    GAME_ACCENT,
    MAX_AGE_SECONDS,
    OpenContainer,
    foot,
)

MAX_COMPONENTS = 40
MAX_CHARACTERS = 3900
CONTAINER_COST = 3


@dataclass(frozen=True)
class EventEntry:
    kind: str
    line: str
    rank_markup: str = ""
    player: str | None = None
    facts: str | None = None
    thumbnail: str | None = None
    media: str | None = None
    league: bool = False


def entry_text(entry: EventEntry) -> str:
    who = (
        f"{entry.rank_markup}**{escape_markdown(entry.player)}** "
        if entry.player
        else ""
    )
    lines = [f"-# {entry.kind}", f"{who}{entry.line}"]
    if entry.facts:
        lines.append(f"-# {escape_markdown(entry.facts)}")
    return "\n".join(lines)


def entry_cost(entry: EventEntry, first: bool) -> int:
    body = (3 if entry.thumbnail else 1) + (1 if entry.media else 0)
    return body if first else body + 1


def needs_new_event(
    open_one: OpenContainer[EventEntry], now: float, entry: EventEntry
) -> bool:
    """True when the entry would pass a cap or the container is a minute old."""
    entries = open_one.lines
    components = CONTAINER_COST + sum(
        entry_cost(e, i == 0) for i, e in enumerate(entries)
    )
    characters = sum(len(entry_text(e)) for e in entries) + len(entry_text(entry))
    return (
        now - open_one.started_at >= MAX_AGE_SECONDS
        or components + entry_cost(entry, not entries) > MAX_COMPONENTS
        or characters > MAX_CHARACTERS
    )


def _entry_items(entry: EventEntry) -> list[discord.ui.Item[Any]]:
    text = discord.ui.TextDisplay(content=entry_text(entry))
    items: list[discord.ui.Item[Any]] = [
        discord.ui.Section(text, accessory=discord.ui.Thumbnail(entry.thumbnail))
        if entry.thumbnail
        else text
    ]
    if entry.media:
        items.append(discord.ui.MediaGallery(discord.MediaGalleryItem(entry.media)))
    return items


def events_view(open_one: OpenContainer[EventEntry]) -> discord.ui.LayoutView:
    children: list[discord.ui.Item[Any]] = []
    for index, entry in enumerate(open_one.lines):
        if index:
            children.append(discord.ui.Separator())
        children += _entry_items(entry)
    league = "Leagues world · " if any(e.league for e in open_one.lines) else ""
    stamp = foot(open_one, "event").replace("-# ", f"-# {league}", 1)
    children += [discord.ui.Separator(), discord.ui.TextDisplay(content=stamp)]
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(discord.ui.Container(*children, accent_colour=GAME_ACCENT))
    return view
