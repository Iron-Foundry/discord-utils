"""The facts a clan event message adds from the member's recent ClanSocket frames.

api-backend keeps each member's structured frames in Valkey for 5 minutes
(`app/services/clansocket/recent_frames.py`). The frame that matches the broadcast
gives the kill count, the price, the quest count and the ids the art needs. A
broadcast with no matching frame shows its line alone.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Frames = dict[str, list[dict[str, Any]]]

FRAME_KINDS = {
    "loot": "loot",
    "clue_item": "clue_completed",
    "levelup": "level_up",
    "quest": "quest_completed",
    "diary": "diary_completed",
    "combat_achievement": "combat_achievement_completed",
    "pet": "pet_drop",
    "collection_log": "collection_log_entry",
    "hcim_death": "death",
}


@dataclass(frozen=True)
class EventFacts:
    text: str | None = None
    item_id: int | None = None
    pet_name: str | None = None


def _same(a: object, b: object) -> bool:
    return str(a or "").strip().casefold() == str(b or "").strip().casefold()


def _loot(d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    for frame in frames:
        for item in frame.get("items", []):
            if _same(item.get("name"), d.get("item_name")):
                value = int(item.get("price") or 0) * int(item.get("qty") or 1)
                kc = f" · {frame['kc']:,} kc" if frame.get("kc") else ""
                return EventFacts(f"{value:,} gp{kc}", item_id=item.get("id"))
    return EventFacts()


def _level(d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    for frame in frames:
        if _same(frame.get("skill"), d.get("skill")):
            xp = int(frame.get("xpBefore") or 0) + int(frame.get("xpGained") or 0)
            return EventFacts(f"{xp:,} xp")
    return EventFacts()


def _quest(_d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    count = int(frames[0].get("questsCompletedBefore") or 0) + 1
    return EventFacts(f"{count:,} quests")


def _diary(_d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    frame = frames[0]
    count = int(frame.get("diariesCompletedBefore") or 0) + 1
    return EventFacts(f"{count} {str(frame.get('tier', '')).lower()} diaries")


def _task(d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    for frame in frames:
        if _same(frame.get("name"), d.get("name")):
            points = int(frame.get("points") or 0)
            total = int(frame.get("pointsBefore") or 0) + points
            return EventFacts(
                f"{frame.get('bossName')} · {points} points · {total:,} points total"
            )
    return EventFacts()


def _clue(_d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    frame = frames[0]
    return EventFacts(
        f"{int(frame.get('total') or 0):,} {str(frame.get('tier', '')).lower()} clues"
    )


def _pet(_d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    frame = frames[0]
    return EventFacts(
        frame.get("sourceName"),
        item_id=frame.get("petItemId"),
        pet_name=frame.get("petName"),
    )


def _death(_d: dict[str, Any], frames: list[dict[str, Any]]) -> EventFacts:
    frame = frames[0]
    parts = [
        f"killed by {frame['causeName']}" if frame.get("causeName") else None,
        frame.get("area"),
    ]
    return EventFacts(" · ".join(p for p in parts if p) or None)


FACTS: dict[str, Callable[[dict[str, Any], list[dict[str, Any]]], EventFacts]] = {
    "loot": _loot,
    "levelup": _level,
    "quest": _quest,
    "diary": _diary,
    "combat_achievement": _task,
    "clue_item": _clue,
    "pet": _pet,
    "hcim_death": _death,
}


def event_kind(event_type: str, data: dict[str, Any]) -> str:
    """The event's kind, with an achievement split into quest, diary or task."""
    if event_type == "achievement":
        return str(data.get("achievement_type") or event_type)
    return event_type


def event_facts(kind: str, data: dict[str, Any], frames: Frames) -> EventFacts:
    """The facts of the newest matching frame, or none when no frame matches."""
    build = FACTS.get(kind)
    found = frames.get(FRAME_KINDS.get(kind, ""), [])
    return build(data, found) if build and found else EventFacts()
