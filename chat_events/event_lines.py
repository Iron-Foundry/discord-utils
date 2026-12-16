"""The kind label and line of each clan event message, from the stream event alone.

The bench page is `previews/clan-chat/events.html` (E1). The ClanSocket frame
facts are added by `event_facts.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from discord.utils import escape_markdown

from chat_events.broadcast_text import strip_broadcast
from chat_events.clan_event_lines import CLAN_LINES
from chat_events.event_line_text import EventLine, bold, format_time, gp

ACHIEVEMENT_KINDS = {
    "quest": "Quest",
    "diary": "Diary",
    "combat_achievement": "Combat achievement",
}


def _loot(d: dict[str, Any]) -> EventLine:
    source = bold(d.get("source"))
    return EventLine("Loot", f"received {bold(d.get('item_name'))} from {source}")


def _clue(d: dict[str, Any]) -> EventLine:
    item = bold(d.get("item_name"))
    return EventLine("Clue reward", f"received {item} from a clue scroll")


def _loot_key(d: dict[str, Any]) -> EventLine:
    worth = bold(gp(d.get("coin_value")))
    return EventLine("Loot key", f"opened a loot key worth {worth}")


def _log(d: dict[str, Any]) -> EventLine:
    item = bold(d.get("item_name"))
    return EventLine("Collection log", f"added {item} to the collection log")


def _level(d: dict[str, Any]) -> EventLine:
    level = bold(f"{d.get('new_level')} {d.get('skill')}")
    return EventLine("Level up", f"reached level {level}")


def _xp(d: dict[str, Any]) -> EventLine:
    xp = bold(f"{int(d.get('xp', 0)):,} xp")
    return EventLine("XP milestone", f"reached {xp} in {bold(d.get('skill'))}")


def _achievement(d: dict[str, Any]) -> EventLine:
    kind = ACHIEVEMENT_KINDS.get(str(d.get("achievement_type")), "Achievement")
    tier = f"the {d['difficulty']} task " if d.get("difficulty") else ""
    return EventLine(kind, f"completed {tier}{bold(d.get('name'))}")


def _pb(d: dict[str, Any]) -> EventLine:
    activity = d.get("activity")
    if d.get("variant"):
        activity = f"{activity} ({d['variant']})"
    time = bold(format_time(float(d.get("time_seconds", 0.0))))
    return EventLine("Personal best", f"set a {bold(activity)} personal best of {time}")


LINES: dict[str, Callable[[dict[str, Any]], EventLine]] = {
    "loot": _loot,
    "clue_item": _clue,
    "loot_key": _loot_key,
    "collection_log": _log,
    "pet": lambda _d: EventLine("Pet", "received a pet"),
    "levelup": _level,
    "xpmilestone": _xp,
    "achievement": _achievement,
    "quest": _achievement,
    "diary": _achievement,
    "combat_achievement": _achievement,
    "personal_best": _pb,
    **CLAN_LINES,
}


def event_line(event_type: str, data: dict[str, Any]) -> EventLine:
    """The label and line of the event; an unknown kind shows its broadcast text."""
    build = LINES.get(event_type)
    if build is not None:
        return build(data)
    text = strip_broadcast(str(data.get("raw_message", "")))
    return EventLine("Broadcast", escape_markdown(text))


def event_player(event_type: str, data: dict[str, Any]) -> str | None:
    """The member an event names first, or None for a clan-wide broadcast."""
    if event_type == "pk":
        return data.get("loser") if data.get("death") else data.get("winner")
    if event_type == "unknown":
        return None
    return data.get("player_name")
