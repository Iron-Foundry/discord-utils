"""The image a clan event message shows, from OSRSClans through api-backend.

Item images and sprites load straight from OSRSClans. The item name map and the
NPC search come through api-backend `/reference/osrs/*`, once per name. A boss or
pet still is the NPC with that exact name and the highest combat level, so a raid
names its final boss in `STILL_NPCS`. Quest reward scrolls use the OSRS Wiki until
OSRSClans serves them.
"""

from __future__ import annotations

from urllib.parse import quote

import httpx
from loguru import logger

OSRS = "https://osrsclans.cc/api/v1/osrs"
WIKI = "https://oldschool.runescape.wiki/images"
LOOT_KEY_ITEM = 26651
COINS_ITEM = 995
COMBAT_ACHIEVEMENT_ITEM = 25956
LEAGUES_SPRITE = 5810

STILL_NPCS = {
    "theatre of blood": "Verzik Vitur",
    "chambers of xeric": "Great Olm",
    "tombs of amascut": "Tumeken's Warden",
    "the gauntlet": "Crystalline Hunllef",
    "the corrupted gauntlet": "Corrupted Hunllef",
    "corrupted gauntlet": "Corrupted Hunllef",
    "inferno": "TzKal-Zuk",
    "fight caves": "TzTok-Jad",
}

SKILL_SPRITES = {
    "attack": 197,
    "strength": 198,
    "defence": 199,
    "ranged": 200,
    "prayer": 201,
    "magic": 202,
    "hitpoints": 203,
    "agility": 204,
    "herblore": 205,
    "thieving": 206,
    "crafting": 207,
    "fletching": 208,
    "mining": 209,
    "smithing": 210,
    "fishing": 211,
    "cooking": 212,
    "firemaking": 213,
    "woodcutting": 214,
    "runecraft": 215,
    "runecrafting": 215,
    "slayer": 216,
    "farming": 217,
    "hunter": 220,
    "construction": 221,
    "overall": 222,
    "sailing": 228,
}


def item_image(item_id: int) -> str:
    return f"{OSRS}/items/{item_id}.webp"


def sprite_image(sprite_id: int, scale: int = 2) -> str:
    return f"{OSRS}/sprites/{sprite_id}.webp?scale={scale}"


def quest_scroll(name: str) -> str:
    return f"{WIKI}/{quote(name.replace(' ', '_'), safe='')}_reward_scroll.png"


def skill_sprite(skill: str) -> str | None:
    sprite = SKILL_SPRITES.get(skill.strip().lower())
    return sprite_image(sprite) if sprite else None


class ArtLookup:
    """The item ids and NPC stills api-backend names, each asked once."""

    def __init__(self, api_url: str) -> None:
        self._api = api_url
        self._items: dict[str, int] | None = None
        self._npcs: dict[str, str | None] = {}

    async def item_ids(self) -> dict[str, int]:
        """Lower-case item name -> id; a failed load is asked again next time."""
        if not self._items:
            self._items = await self._item_names()
        return self._items

    async def item_by_name(self, name: str) -> str | None:
        item_id = (await self.item_ids()).get(name.strip().casefold())
        return item_image(item_id) if item_id else None

    async def npc_still(self, name: str) -> str | None:
        target = STILL_NPCS.get(name.strip().casefold(), name)
        key = target.casefold()
        if key not in self._npcs:
            self._npcs[key] = await self._npc_image(target)
        return self._npcs[key]

    async def _item_names(self) -> dict[str, int]:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                answer = await client.get(f"{self._api}/reference/osrs/items/names")
                answer.raise_for_status()
        except httpx.HTTPError:
            logger.exception("Event art: the item name map did not load")
            return {}
        names: dict[str, int] = {}
        for item_id, name in answer.json().items():
            names.setdefault(str(name).casefold(), int(item_id))
        return names

    async def _npc_image(self, name: str) -> str | None:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                answer = await client.get(
                    f"{self._api}/reference/osrs/npcs", params={"q": name, "limit": 50}
                )
                answer.raise_for_status()
        except httpx.HTTPError:
            logger.exception("Event art: no NPC search for {}", name)
            return None
        same = [
            n
            for n in answer.json()["items"]
            if str(n["name"]).casefold() == name.casefold()
        ]
        if not same:
            return None
        best = max(same, key=lambda n: (n.get("combat_level") or 0, -int(n["id"])))
        return str(best["image_url"])
