"""Build the OSRS Wiki image addresses that the clan event embeds show."""

from __future__ import annotations

from urllib.parse import quote

WIKI_BASE = "https://oldschool.runescape.wiki/images"
LEAGUES_ICON_URL = f"{WIKI_BASE}/Leagues_icon.png"
HCIM_BADGE_URL = f"{WIKI_BASE}/Hardcore_ironman_chat_badge.png"


def _wiki_name(name: str) -> str:
    return quote(name.replace(" ", "_"), safe="")


def item_image_url(item_name: str) -> str:
    """Return the Wiki detail image of an item."""
    return f"{WIKI_BASE}/{_wiki_name(item_name)}_detail.png"


def rank_image_url(rank: str) -> str:
    """Return the Wiki clan rank icon."""
    name = "Deputy_owner" if rank == "Deputy Owner" else _wiki_name(rank)
    return f"{WIKI_BASE}/Clan_icon_-_{name}.png"


def quest_scroll_url(quest: str) -> str:
    """Return the Wiki reward scroll image of a quest."""
    return f"{WIKI_BASE}/{_wiki_name(quest)}_reward_scroll.png"


def skill_icon_url(skill: str) -> str:
    """Return the Wiki detail icon of a skill."""
    return f"{WIKI_BASE}/{_wiki_name(skill)}_icon_(detail).png"
