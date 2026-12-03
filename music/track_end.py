"""What a session does when Lavalink ends a track or reports it stuck.

Lavalink names the reason a track ended. A finished track moves the queue on
under the loop mode. A track that failed to load never played: the history and
the stats never count it, and a track loop never replays it. It gets one more
try from SoundCloud, then the queue moves on. Playback stops after
MAX_FAILED_IN_A_ROW failures in a row, so an outage on one source cannot empty
the queue in seconds. The session itself causes every other end reason, and
the control that caused it already chose the next track.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import wavelink
from loguru import logger

from music.history import PLAYED
from music.models import LoopMode, Track
from music.resolve import SOURCE_PREFIXES

if TYPE_CHECKING:
    from music.session import MusicSession

FINISHED = "finished"
LOAD_FAILED = "loadFailed"
FALLBACK_SOURCE = "soundcloud"
MAX_FAILED_IN_A_ROW = 3


async def advance(session: MusicSession, reason: str) -> Track | None:
    """Start what follows a track that ended for the given Lavalink reason."""
    if reason == LOAD_FAILED:
        return await recover(session)
    if reason != FINISHED:
        return None

    session.failed_in_a_row = 0
    current = await session.state.current()
    if current is not None:
        await session.history.record(current, PLAYED, current.length_ms)
        # Lavalink sends its start event before a track can fail, so only a
        # finished track proves that audio played.
        logger.info(
            "Music: played {!r} from {} in channel {}",
            current.title,
            current.played_source,
            session.voice_channel_id,
        )

    mode = await session.state.loop()
    if mode is LoopMode.TRACK and current is not None:
        return await session.play(current)
    if mode is LoopMode.QUEUE and current is not None:
        await session.queue.add([current])
    return await session.play_next()


async def recover(session: MusicSession) -> Track | None:
    """Replace a track that cannot play with its fallback or the next track."""
    current = await session.state.current()
    if current is None:
        return None
    await session.activity.push(session.bot_id, "could not play", current.title)

    fallback = await find_fallback(current, node=session.node)
    if fallback is not None:
        return await session.start(current, fallback, FALLBACK_SOURCE)

    session.failed_in_a_row += 1
    if session.failed_in_a_row >= MAX_FAILED_IN_A_ROW:
        await stop_after_failures(session)
        return None
    return await session.play_next()


async def find_fallback(
    track: Track, *, node: wavelink.Node
) -> wavelink.Playable | None:
    """SoundCloud audio for a track that another source could not play."""
    if track.played_source == FALLBACK_SOURCE:
        return None
    query = f"{track.title} {track.author}".strip()
    try:
        found = await wavelink.Playable.search(
            query, source=SOURCE_PREFIXES[FALLBACK_SOURCE], node=node
        )
    except wavelink.LavalinkLoadException as exc:
        # The fallback is a second try. When its search fails, the track stays
        # failed, and the queue must still move on.
        logger.warning("Music: no fallback for {!r}: {}", track.title, exc)
        return None
    playables = list(found)
    return playables[0] if playables else None


async def stop_after_failures(session: MusicSession) -> None:
    """Stop playback and keep the queue, so a user can start it again."""
    session.failed_in_a_row = 0
    await session.state.set_current(None)
    await session.player.stop(force=True)
    await session.activity.push(
        session.bot_id,
        "stopped playback",
        f"{MAX_FAILED_IN_A_ROW} tracks in a row could not play",
    )
    logger.warning(
        "Music: stopped channel {} after {} failed tracks in a row",
        session.voice_channel_id,
        MAX_FAILED_IN_A_ROW,
    )
    await session.changed()
