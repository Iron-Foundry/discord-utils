"""What a session plays after Lavalink ends a track, over a real Valkey queue.

The fake player replaces Lavalink, and a fake search replaces the SoundCloud
lookup. The queue, the state hash, the history and the event stream are real.
"""

from __future__ import annotations

from typing import Any

import pytest
import wavelink
from loguru import logger
from valkey.asyncio import Valkey

from music import keys
from music.models import LoopMode, Track
from music.session import MusicSession
from music.stats import TRACK_PLAYED
from music.track_end import (
    FALLBACK_SOURCE,
    FINISHED,
    LOAD_FAILED,
    MAX_FAILED_IN_A_ROW,
    advance,
)
from tests.factories import make_playable, make_track
from tests.fake_player import BOT_ID, FakePlayer

pytestmark = pytest.mark.integration


def stub_search(monkeypatch: pytest.MonkeyPatch, *results: Any) -> list[str]:
    """Answer SoundCloud searches with the given playables, and record queries."""
    queries: list[str] = []

    async def search(query: str, *, source: str, node: Any) -> list[Any]:
        queries.append(f"{source}:{query}")
        return list(results)

    monkeypatch.setattr(wavelink.Playable, "search", search)
    return queries


def soundcloud(identifier: str) -> wavelink.Playable:
    return make_playable(identifier=identifier, source=FALLBACK_SOURCE)


async def stream_events(valkey: Valkey) -> list[bytes]:
    entries = await valkey.xrange(keys.EVENTS)
    return [fields[b"event"] for _, fields in entries]


async def start_queue(session: MusicSession, *tracks: Track) -> None:
    await session.queue.add(list(tracks))
    await session.play_next()


async def test_a_finished_track_plays_the_next(
    session: MusicSession, player: FakePlayer
) -> None:
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))

    await advance(session, FINISHED)
    assert player.played == ["t0", "t1"]
    assert await session.queue.length() == 0


async def test_a_track_loop_repeats_a_finished_track(
    session: MusicSession, player: FakePlayer
) -> None:
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))
    await session.state.set_loop(LoopMode.TRACK)

    await advance(session, FINISHED)
    assert player.played == ["t0", "t0"]
    assert await session.queue.length() == 1


async def test_a_queue_loop_recycles_a_finished_track(
    session: MusicSession, player: FakePlayer
) -> None:
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))
    await session.state.set_loop(LoopMode.QUEUE)

    await advance(session, FINISHED)
    assert player.played == ["t0", "t1"]
    assert [track.identifier for track in await session.queue.all()] == ["t0"]


@pytest.mark.parametrize("reason", ["replaced", "stopped", "cleanup"])
async def test_our_own_end_reasons_start_nothing(
    session: MusicSession, player: FakePlayer, reason: str
) -> None:
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))

    assert await advance(session, reason) is None
    assert player.played == ["t0"]


async def test_a_finished_track_counts_as_played(
    session: MusicSession, valkey: Valkey
) -> None:
    await start_queue(session, make_track(identifier="t0", length=1000))

    await advance(session, FINISHED)
    assert TRACK_PLAYED.encode() in await stream_events(valkey)


async def test_only_a_finished_track_logs_a_play(
    session: MusicSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_search(monkeypatch)
    failed = make_track(identifier="t0", title="Failed")
    finished = make_track(identifier="t1", title="Finished")
    await start_queue(session, failed, finished)
    lines: list[str] = []
    sink = logger.add(lambda message: lines.append(str(message)), format="{message}")
    try:
        await advance(session, LOAD_FAILED)
        await advance(session, FINISHED)
    finally:
        logger.remove(sink)

    plays = [line for line in lines if line.startswith("Music: played")]
    channel = session.voice_channel_id
    assert plays == [f"Music: played 'Finished' from youtube in channel {channel}\n"]


async def test_a_failed_track_plays_from_soundcloud(
    session: MusicSession,
    player: FakePlayer,
    valkey: Valkey,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    queries = stub_search(monkeypatch, soundcloud("sc-t0"))
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))

    await advance(session, LOAD_FAILED)

    assert queries == ["scsearch:Zanaris Nocturne Barbarian Assault"]
    assert player.played == ["t0", "sc-t0"]
    current = await session.state.current()
    assert current is not None and current.played_source == FALLBACK_SOURCE
    assert await session.queue.length() == 1
    assert TRACK_PLAYED.encode() not in await stream_events(valkey)
    assert await session.history.recent() == []
    entry = (await session.activity.recent())[0]
    assert (entry.actor_id, entry.action) == (BOT_ID, "could not play")


async def search_nothing(query: str, *, source: str, node: Any) -> list[Any]:
    return []


async def search_failing(query: str, *, source: str, node: Any) -> list[Any]:
    raise wavelink.LavalinkLoadException(
        data={"message": "down", "severity": "common", "cause": "test"}
    )


@pytest.mark.parametrize("search", [search_nothing, search_failing])
async def test_a_failed_track_without_fallback_moves_on(
    session: MusicSession,
    player: FakePlayer,
    monkeypatch: pytest.MonkeyPatch,
    search: Any,
) -> None:
    monkeypatch.setattr(wavelink.Playable, "search", search)
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))

    await advance(session, LOAD_FAILED)

    assert player.played == ["t0", "t1"]
    assert await session.history.recent() == []


async def test_a_failed_fallback_moves_on(
    session: MusicSession, player: FakePlayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_search(monkeypatch, soundcloud("sc-t0"))
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))

    await advance(session, LOAD_FAILED)
    await advance(session, LOAD_FAILED)

    assert player.played == ["t0", "sc-t0", "t1"]


async def test_a_track_loop_skips_a_failed_track(
    session: MusicSession, player: FakePlayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_search(monkeypatch)
    await start_queue(session, make_track(identifier="t0"), make_track(identifier="t1"))
    await session.state.set_loop(LoopMode.TRACK)

    await advance(session, LOAD_FAILED)
    assert player.played == ["t0", "t1"]


async def test_failures_in_a_row_stop_playback(
    session: MusicSession, player: FakePlayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_search(monkeypatch)
    tracks = [make_track(identifier=f"t{i}") for i in range(MAX_FAILED_IN_A_ROW + 2)]
    await start_queue(session, *tracks)

    for _ in range(MAX_FAILED_IN_A_ROW):
        await advance(session, LOAD_FAILED)

    assert player.stopped
    assert len(player.played) == MAX_FAILED_IN_A_ROW
    assert await session.state.current() is None
    assert await session.queue.length() == 2
    assert session.failed_in_a_row == 0


async def test_a_finished_track_resets_the_failure_count(
    session: MusicSession, player: FakePlayer, monkeypatch: pytest.MonkeyPatch
) -> None:
    stub_search(monkeypatch)
    tracks = [make_track(identifier=f"t{i}") for i in range(MAX_FAILED_IN_A_ROW + 2)]
    await start_queue(session, *tracks)

    await advance(session, LOAD_FAILED)
    await advance(session, FINISHED)
    for _ in range(MAX_FAILED_IN_A_ROW - 1):
        await advance(session, LOAD_FAILED)

    assert not player.stopped
    assert await session.state.current() is not None
