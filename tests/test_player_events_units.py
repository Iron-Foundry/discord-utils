"""The log line that counts plays, written from Lavalink's track start event.

A play request that Lavalink accepts can still fail before any audio starts.
The "playing" line therefore waits for the start event, so a count of these
lines is a count of tracks that started.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

from loguru import logger

from music.player_events import PlayerEvents
from music.session import MusicSession
from tests.factories import make_playable

CHANNEL_ID = 999


async def close(_voice_channel_id: int) -> None:
    return None


async def test_track_start_writes_the_playing_line() -> None:
    session = cast(MusicSession, SimpleNamespace(voice_channel_id=CHANNEL_ID))
    events = PlayerEvents({CHANNEL_ID: session}, close)
    payload: Any = SimpleNamespace(
        player=SimpleNamespace(channel=SimpleNamespace(id=CHANNEL_ID)),
        track=make_playable(title="Zanaris Nocturne", source="soundcloud"),
    )
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(str(message)), format="{message}")
    try:
        await events.track_start(payload)
    finally:
        logger.remove(sink)

    assert lines == [
        "Music: playing 'Zanaris Nocturne' from soundcloud in channel 999\n"
    ]
