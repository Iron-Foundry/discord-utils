"""The online status message. No Valkey, no Discord connection."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from chat_events import online_poster
from chat_events.online_poster import OnlinePoster, OnlineWindow
from chat_events.online_status import by_rank, names_line
from chat_events.rank_emojis import rank_emojis

TITLES = {"Owner": 127, "Ruby": 30, "Sapphire": 10}


def test_names_sort_by_rank_then_name() -> None:
    members = [("Sapphire", "bob"), ("Owner", "Zed"), ("Ruby", "amy"), ("", "Ann")]
    assert by_rank(members, TITLES) == [
        ("Owner", "Zed"),
        ("Ruby", "amy"),
        ("Sapphire", "bob"),
        ("", "Ann"),
    ]


def test_names_past_the_budget_show_a_count() -> None:
    line = names_line([f"name{i:02}" for i in range(10)], budget=40)
    assert line.endswith("and 7 more")
    assert len(line) <= 40


@pytest.mark.parametrize(
    ("window", "posted"),
    [
        (OnlineWindow([("Ruby", "Iron Ada")], 2, TITLES), True),
        (OnlineWindow([], 0, TITLES), False),
    ],
)
async def test_post_closes_relay_and_skips_empty(
    monkeypatch: pytest.MonkeyPatch, window: OnlineWindow, posted: bool
) -> None:
    monkeypatch.setattr(online_poster, "take_online", AsyncMock(return_value=window))
    channel = MagicMock(spec=discord.TextChannel)
    channel.send = AsyncMock()
    close = AsyncMock()
    poster = OnlinePoster(
        MagicMock(), lambda: channel, lambda: rank_emojis([]), close, lambda: 0.0
    )

    await poster.post()

    assert channel.send.await_count == int(posted)
    assert close.await_count == int(posted)
