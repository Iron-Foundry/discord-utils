"""Build a member's Final Stats from their Wise Old Man snapshot and api-backend facts."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from chat_events.event_art import SKILL_SPRITES
from chat_events.final_stats.model import (
    CLUE_CASKETS,
    SKILL_TAB_ORDER,
    TIER_SPRITES,
    CountRow,
    FinalStats,
    SkillRow,
    TierRow,
    boss_sprite,
)
from chat_events.metric_names import MetricIndex

LOG_METRIC = "collections_logged"


def _score(section: Mapping[str, Any], key: str, field: str) -> int:
    return max(0, int((section.get(key) or {}).get(field) or 0))


def skill_rows(snapshot: Mapping[str, Any], names: MetricIndex) -> list[SkillRow]:
    skills = snapshot.get("skills") or {}
    display = {n.metric: n.display_name for n in names.names if n.kind == "skill"}
    return [
        SkillRow(
            name=display.get(key, key.title()),
            sprite_id=SKILL_SPRITES.get(key),
            level=max(1, _score(skills, key, "level")),
            xp=_score(skills, key, "experience"),
        )
        for key in SKILL_TAB_ORDER
        if key in skills
    ]


def kill_count_rows(
    snapshot: Mapping[str, Any], names: MetricIndex, sprites: Mapping[str, int]
) -> list[CountRow]:
    """Every boss WOM tracks, zeros kept, in WOM order."""
    bosses = snapshot.get("bosses") or {}
    return [
        CountRow(
            n.display_name,
            boss_sprite(n.metric, sprites),
            _score(bosses, n.metric, "kills"),
        )
        for n in names.names
        if n.kind == "boss"
    ]


def clue_rows(snapshot: Mapping[str, Any], names: MetricIndex) -> list[CountRow]:
    activities = snapshot.get("activities") or {}
    return [
        CountRow(
            n.display_name.removeprefix("Clue Scrolls (").removesuffix(")"),
            CLUE_CASKETS.get(n.metric),
            _score(activities, n.metric, "score"),
        )
        for n in names.single_clue_tiers()
    ]


def tier_rows(facts: Mapping[str, Any]) -> list[TierRow] | None:
    achievements = facts.get("combat_achievements")
    if not achievements:
        return None
    return [
        TierRow(t["tier"], TIER_SPRITES.get(t["tier"]), t["done"], t["total"])
        for t in achievements["tiers"]
    ]


def final_stats(
    player: Mapping[str, Any],
    names: MetricIndex,
    sprites: Mapping[str, int],
    facts: Mapping[str, Any],
    item_ids: Mapping[str, int],
) -> FinalStats:
    """`facts` is api-backend's `/clansocket/final-stats` answer; `item_ids` maps
    a lower-case item name to its id."""
    snapshot = (player.get("latestSnapshot") or {}).get("data") or {}
    overall = (snapshot.get("skills") or {}).get("overall") or {}
    log = facts.get("collection_log")
    activities = snapshot.get("activities") or {}
    notable = [
        item_ids.get(i["item_name"].casefold()) for i in facts.get("notable_items", [])
    ]
    return FinalStats(
        rsn=str(player.get("displayName") or player.get("username") or ""),
        skills=skill_rows(snapshot, names),
        total_level=max(0, int(overall.get("level") or 0)),
        total_xp=max(0, int(overall.get("experience") or 0)),
        kill_counts=kill_count_rows(snapshot, names, sprites),
        clues=clue_rows(snapshot, names),
        tiers=tier_rows(facts),
        points=int((facts.get("combat_achievements") or {}).get("points") or 0),
        notable_ids=[i for i in notable if i],
        log_count=log["item_count"]
        if log
        else _score(activities, LOG_METRIC, "score") or None,
        log_ids=[i["item_id"] for i in log["rarest"]] if log else [],
    )
