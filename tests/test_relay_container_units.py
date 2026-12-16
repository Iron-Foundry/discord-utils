"""The relay containers: when a new one opens, the edit gap, and the rank icon."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from chat_events import relay_stream
from chat_events.rank_emojis import emoji_name, rank_emojis
from chat_events.relay_container import (
    MAX_AGE_SECONDS,
    MAX_LINES,
    OpenContainer,
    game_chat_view,
    needs_new,
)
from chat_events.relay_stream import RelayStream


@pytest.mark.parametrize(
    ("lines", "age", "line", "new"),
    [
        (MAX_LINES - 1, 0, "hi", False),
        (MAX_LINES, 0, "hi", True),
        (1, MAX_AGE_SECONDS - 1, "hi", False),
        (1, MAX_AGE_SECONDS, "hi", True),
        (1, 0, "x" * 3900, True),
    ],
    ids=["24-lines", "25-lines", "59-seconds", "60-seconds", "char-cap"],
)
def test_new_container_at_25_lines_or_a_minute(
    lines: int, age: int, line: str, new: bool
) -> None:
    open_one = OpenContainer(started_at=1000.0, lines=["a"] * lines)

    assert needs_new(open_one, 1000.0 + age, line) is new


@pytest.mark.parametrize(
    ("rank", "name"),
    [("Deputy Owner", "rank_deputy_owner"), ("deputy_owner", "rank_deputy_owner")],
)
def test_roster_title_and_role_share_an_emoji(rank: str, name: str) -> None:
    emojis = rank_emojis([(name, 42), ("other", 7)])

    assert (emoji_name(rank), emojis.markup(rank)) == (name, f"<:{name}:42> ")


async def test_burst_of_lines_is_one_send_and_one_edit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = [1000.0]
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(relay_stream.asyncio, "sleep", fake_sleep)
    message = MagicMock()
    message.edit = AsyncMock()
    channel = MagicMock()
    channel.send = AsyncMock(return_value=message)
    stream = RelayStream[str](
        lambda: channel, game_chat_view, needs_new, clock=lambda: clock[0]
    )

    await stream.add("first")
    await stream._flush_task  # type: ignore[misc]
    for text in ("second", "third"):
        await stream.add(text)
    await stream.close()

    assert (channel.send.await_count, message.edit.await_count) == (1, 1)
    assert waits[-1] == pytest.approx(relay_stream.EDIT_GAP_SECONDS)
