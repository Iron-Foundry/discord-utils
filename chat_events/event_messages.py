"""Build the E1 entry of one clan event: its line, its ClanSocket facts and its art."""

from __future__ import annotations

import json
from typing import Any

from discord.utils import escape_markdown
from valkey.asyncio import Valkey

from chat_events.broadcast_text import clean_text, is_leagues
from chat_events.event_art import (
    COINS_ITEM,
    COMBAT_ACHIEVEMENT_ITEM,
    LEAGUES_SPRITE,
    LOOT_KEY_ITEM,
    ArtLookup,
    item_image,
    quest_scroll,
    skill_sprite,
    sprite_image,
)
from chat_events.event_container import EventEntry
from chat_events.event_facts import FRAME_KINDS, EventFacts, event_facts, event_kind
from chat_events.event_lines import EventLine, event_line, event_player
from chat_events.rank_emojis import RankEmojis

RECENT_KEY = "foundry:clansocket:recent:{kind}:{rsn}"
RANKS_KEY = "foundry:clansocket:ranks"
PK_KILL_SPRITE = 523
PK_DEATH_SPRITE = 524
FIXED_ITEMS = {
    "loot_key": LOOT_KEY_ITEM,
    "coffer_donation": COINS_ITEM,
    "coffer_withdrawal": COINS_ITEM,
    "combat_achievement": COMBAT_ACHIEVEMENT_ITEM,
}
ITEM_KINDS = ("loot", "clue_item", "collection_log")


def _name_key(rsn: str) -> str:
    return rsn.replace("\xa0", " ").strip().casefold()


async def roster_rank(valkey: Valkey, player: str | None) -> str | None:
    """The member's rank title from the latest ClanSocket roster, if it names them."""
    if not player:
        return None
    rank = await valkey.hget(RANKS_KEY, _name_key(player))  # type: ignore[misc]
    return rank.decode() if isinstance(rank, bytes) else rank


async def recent_frames(
    valkey: Valkey, kind: str, player: str | None
) -> dict[str, Any]:
    """The member's recent frames of the kind's frame type, newest first."""
    frame_kind = FRAME_KINDS.get(kind)
    if not frame_kind or not player:
        return {}
    key = RECENT_KEY.format(kind=frame_kind, rsn=_name_key(player))
    raw = await valkey.lrange(key, 0, -1)  # type: ignore[misc]
    return {frame_kind: [json.loads(item) for item in raw]}


async def _art(
    kind: str, data: dict[str, Any], facts: EventFacts, art: ArtLookup
) -> tuple[str | None, str | None]:
    """(thumbnail, media) of the event."""
    if kind in FIXED_ITEMS:
        return item_image(FIXED_ITEMS[kind]), None
    if kind in ITEM_KINDS:
        if facts.item_id:
            return item_image(facts.item_id), None
        return await art.item_by_name(str(data.get("item_name", ""))), None
    if kind in ("levelup", "xpmilestone"):
        return skill_sprite(str(data.get("skill", ""))), None
    if kind == "quest":
        return None, quest_scroll(str(data.get("name", "")))
    if kind == "pet" and facts.pet_name:
        return await art.npc_still(facts.pet_name), None
    if kind == "personal_best":
        return await art.npc_still(str(data.get("activity", ""))), None
    if kind == "pk":
        sprite = PK_DEATH_SPRITE if data.get("death") else PK_KILL_SPRITE
        return sprite_image(sprite), None
    if kind.startswith("league_"):
        return sprite_image(LEAGUES_SPRITE), None
    return None, None


async def event_entry(
    event_type: str,
    data: dict[str, Any],
    valkey: Valkey,
    art: ArtLookup,
    emojis: RankEmojis,
) -> EventEntry:
    kind = event_kind(event_type, data)
    player = event_player(event_type, data)
    facts = event_facts(kind, data, await recent_frames(valkey, kind, player))
    line = event_line(kind, data)
    if kind == "pet" and facts.pet_name:
        line = EventLine(line.kind, f"received **{escape_markdown(facts.pet_name)}**")
    thumbnail, media = await _art(kind, data, facts, art)
    return EventEntry(
        kind=line.kind,
        line=line.line,
        rank_markup=emojis.markup(await roster_rank(valkey, player)),
        player=clean_text(player) if player else None,
        facts=facts.text,
        thumbnail=thumbnail,
        media=media,
        league=is_leagues(data),
    )
