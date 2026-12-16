"""The facts a hardcore death's Final Stats images show, and the OSRSClans sprites
that stand beside them.

Sprite ids are OSRSClans `Staticons` (skills), `IconBoss25x25` (bosses),
`CaTierSwords` (task tiers) and `IconActivities25x25` (the collection log).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

SKILL_TAB_ORDER = (
    "attack", "hitpoints", "mining",
    "strength", "agility", "smithing",
    "defence", "herblore", "fishing",
    "ranged", "thieving", "cooking",
    "prayer", "crafting", "firemaking",
    "magic", "fletching", "woodcutting",
    "runecrafting", "slayer", "farming",
    "construction", "hunter", "sailing",
)  # fmt: skip
TOTAL_SPRITE = 222
COLLECTION_LOG_SPRITE = 6390
TIER_SPRITES = {
    "Easy": 3393,
    "Medium": 3394,
    "Hard": 3395,
    "Elite": 3396,
    "Master": 3397,
    "Grandmaster": 3398,
}
CLUE_CASKETS = {
    "clue_scrolls_beginner": 23245,
    "clue_scrolls_easy": 20546,
    "clue_scrolls_medium": 20545,
    "clue_scrolls_hard": 20544,
    "clue_scrolls_elite": 20543,
    "clue_scrolls_master": 19836,
}


@dataclass(frozen=True)
class SkillRow:
    name: str
    sprite_id: int | None
    level: int
    xp: int


@dataclass(frozen=True)
class CountRow:
    name: str
    image_id: int | None
    count: int


@dataclass(frozen=True)
class TierRow:
    tier: str
    sprite_id: int | None
    done: int
    total: int


@dataclass(frozen=True)
class FinalStats:
    rsn: str
    skills: list[SkillRow]
    total_level: int
    total_xp: int
    kill_counts: list[CountRow]
    clues: list[CountRow]
    tiers: list[TierRow] | None = None
    points: int = 0
    notable_ids: list[int] = field(default_factory=list)
    log_count: int | None = None
    log_ids: list[int] = field(default_factory=list)


SPRITE_NAMES = {"THE_FRACTURED_ARCHIVE": "Archive Guardian"}


def boss_sprite(metric: str, sprites: Mapping[str, int]) -> int | None:
    """The boss icon whose name is the WOM key, or holds it as one of its words."""
    key = metric.upper()
    for name in (
        SPRITE_NAMES.get(key, key),
        key,
        key.removeprefix("THE_"),
        key.removesuffix("_HARD_MODE"),
        key.removeprefix("PHOSANIS_"),
    ):
        if name in sprites:
            return sprites[name]
    for name, sprite_id in sprites.items():
        words = name.split("_")
        if len(words) > 1 and key in words:
            return sprite_id
    return None
