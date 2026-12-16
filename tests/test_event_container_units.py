"""The E1 clan event containers. No Valkey, no Discord connection."""

from __future__ import annotations

from typing import Any

import pytest

from chat_events.event_container import (
    MAX_COMPONENTS,
    EventEntry,
    events_view,
    needs_new_event,
)
from chat_events.event_facts import event_facts, event_kind
from chat_events.event_line_text import format_time
from chat_events.event_lines import event_line, event_player
from chat_events.relay_container import OpenContainer

WITH_ART = EventEntry("Loot", "received x", player="A", thumbnail="https://a/1.webp")


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(83.4, "1:23.40"), (754.0, "12:34"), (3754.2, "1:02:34.20"), (5.0, "0:05")],
)
def test_format_time_matches_game_clock(seconds: float, expected: str) -> None:
    assert format_time(seconds) == expected


@pytest.mark.parametrize(
    ("event_type", "data", "line"),
    [
        (
            "pk",
            {"loser": "B", "gp_exchanged": 1000},
            "defeated **B** and looted **1,000 gp**",
        ),
        (
            "pk",
            {"winner": "A", "loser": "B", "gp_exchanged": None, "death": True},
            "was defeated by **A**",
        ),
        ("coffer_donation", {"amount": 5000}, "deposited **5,000 gp** into the coffer"),
        ("unknown", {"raw_message": "CA_ID:12|<img=2>X did a thing"}, "X did a thing"),
    ],
)
def test_event_line_per_kind(event_type: str, data: dict[str, Any], line: str) -> None:
    assert event_line(event_type, data).line == line


def test_loot_facts_come_from_the_matching_frame() -> None:
    frames = {
        "loot": [
            {
                "kc": 418,
                "items": [
                    {"id": 11286, "name": "Draconic visage", "qty": 1, "price": 3800000}
                ],
            }
        ]
    }
    facts = event_facts("loot", {"item_name": "Draconic visage"}, frames)
    assert (facts.text, facts.item_id) == ("3,800,000 gp · 418 kc", 11286)
    assert event_facts("loot", {"item_name": "Other"}, frames).text is None


@pytest.mark.parametrize(("death", "member"), [(False, "A"), (True, "B")])
def test_pk_names_the_clan_member(death: bool, member: str) -> None:
    assert event_player("pk", {"winner": "A", "loser": "B", "death": death}) == member


def test_achievement_kind_splits_by_type() -> None:
    assert event_kind("achievement", {"achievement_type": "quest"}) == "quest"


def test_events_split_before_the_component_cap() -> None:
    open_one = OpenContainer[EventEntry](started_at=0.0)
    while not needs_new_event(open_one, 1.0, WITH_ART):
        open_one.lines.append(WITH_ART)

    components = events_view(open_one).total_children_count
    assert components <= MAX_COMPONENTS
    assert len(open_one.lines) == 9


def test_events_split_after_a_minute() -> None:
    open_one = OpenContainer[EventEntry](started_at=0.0, lines=[WITH_ART])
    assert not needs_new_event(open_one, 59.0, WITH_ART)
    assert needs_new_event(open_one, 60.0, WITH_ART)
