"""The online status message (S1, by rank): who was online with ClanSocket since the last one.

The bench page is `previews/clan-chat/status.html`. Names sort by the clan's
numeric rank, highest first, then by name. A Discord layout message holds at most
4000 characters, so names past the budget show as a count.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import discord
from discord.utils import escape_markdown

from chat_events.rank_emojis import RankEmojis
from chat_events.relay_container import GAME_ACCENT

NAMES_BUDGET = 3800


def by_rank(
    members: Sequence[tuple[str, str]], title_ranks: Mapping[str, int]
) -> list[tuple[str, str]]:
    """(rank title, RSN) pairs, highest rank first; an unknown title sorts last."""
    return sorted(
        members, key=lambda m: (-title_ranks.get(m[0], -999), m[1].casefold())
    )


def names_line(names: Sequence[str], budget: int = NAMES_BUDGET) -> str:
    """The names joined by commas, with "and N more" once the budget runs out."""
    shown: list[str] = []
    used = 0
    for index, name in enumerate(names):
        rest = len(names) - index
        if used + len(name) + 2 > budget - len(f" and {rest} more"):
            return ", ".join(shown) + f" and {rest} more"
        shown.append(name)
        used += len(name) + 2
    return ", ".join(shown)


def online_view(
    members: Sequence[tuple[str, str]],
    hidden: int,
    title_ranks: Mapping[str, int],
    emojis: RankEmojis,
    since: float,
) -> discord.ui.LayoutView:
    names = [
        f"{emojis.markup(title)}**{escape_markdown(rsn)}**"
        for title, rsn in by_rank(members, title_ranks)
    ]
    head = f"**{len(members) + hidden} online** · {hidden} hidden"
    children: list[discord.ui.Item[Any]] = [discord.ui.TextDisplay(content=head)]
    if names:
        children.append(discord.ui.TextDisplay(content=names_line(names)))
    children += [
        discord.ui.Separator(),
        discord.ui.TextDisplay(content=f"-# Since <t:{int(since) // 60 * 60}:t>"),
    ]
    view = discord.ui.LayoutView(timeout=None)
    view.add_item(discord.ui.Container(*children, accent_colour=GAME_ACCENT))
    return view
