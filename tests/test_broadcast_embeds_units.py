"""The clan event embeds. No Valkey, no Discord connection."""

from __future__ import annotations

from typing import Any

import pytest

from chat_events.broadcast_embeds import build_embed
from chat_events.progress_embeds import format_time


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(83.4, "1:23.40"), (754.0, "12:34"), (3754.2, "1:02:34.20"), (5.0, "0:05")],
)
def test_format_time_matches_game_clock(seconds: float, expected: str) -> None:
    assert format_time(seconds) == expected


@pytest.mark.parametrize(
    ("event_type", "data", "description", "footer"),
    [
        (
            "unknown",
            {"raw_message": "CA_ID:12|<img=2>X did a thing"},
            "X did a thing",
            None,
        ),
        (
            "pk",
            {
                "winner": "A",
                "loser": "B",
                "gp_exchanged": 1000,
                "is_league_world": True,
            },
            "**A** defeated **B** and looted **1,000 gp**",
            "Leagues World",
        ),
    ],
)
def test_build_embed_routes_and_marks_leagues(
    event_type: str, data: dict[str, Any], description: str, footer: str | None
) -> None:
    embed = build_embed(event_type, data)
    assert embed is not None
    assert (embed.description, embed.footer.text) == (description, footer)


def test_build_embed_skips_unhandled_type() -> None:
    assert build_embed("no_such_type", {}) is None
