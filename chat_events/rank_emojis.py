"""The clan rank icon emoji a relay line opens with, found by the member's rank.

The ClanSocket roster names a rank by its title ("Deputy Owner") and the users
table by its WOM role ("deputy_owner"); both reach the same slug.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

EMOJI_PREFIX = "rank_"
EMOJI_NAME_MAX = 32


def rank_slug(rank: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", rank.lower()).strip("_")


def emoji_name(rank: str) -> str:
    """The application emoji name of a rank icon, within Discord's 32 characters."""
    return f"{EMOJI_PREFIX}{rank_slug(rank)}"[:EMOJI_NAME_MAX]


@dataclass(frozen=True)
class RankEmojis:
    by_name: dict[str, int]

    def markup(self, rank: str | None) -> str:
        """`<:rank_x:id>` followed by a space, or empty for an unknown rank."""
        if not rank:
            return ""
        name = emoji_name(rank)
        emoji_id = self.by_name.get(name)
        return f"<:{name}:{emoji_id}> " if emoji_id else ""


def rank_emojis(emojis: Iterable[tuple[str, int]]) -> RankEmojis:
    """The rank icon emojis among the application's emojis, by name."""
    return RankEmojis(
        {name: eid for name, eid in emojis if name.startswith(EMOJI_PREFIX)}
    )
