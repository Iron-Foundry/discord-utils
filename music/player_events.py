"""Routes a player bot's wavelink events to the session that owns the player.

wavelink dispatches playback events onto the client that owns the node, so each
player bot carries one handler per event. This module sets those handlers and
finds the session for each event. It decides nothing about playback itself.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

import wavelink
from loguru import logger

from music.client import PlayerClient
from music.session import MusicSession
from music.track_end import advance, recover

SessionCloser = Callable[[int], Awaitable[None]]


class PlayerEvents:
    """The wavelink event handlers for all player bots of one manager."""

    def __init__(self, sessions: dict[int, MusicSession], close: SessionCloser) -> None:
        self._sessions = sessions
        self._close = close

    def attach(self, client: PlayerClient) -> None:
        """Send this player bot's playback events to these handlers."""
        client.track_start_handler = self.track_start
        client.track_end_handler = self.track_end
        client.track_stuck_handler = self.track_stuck
        client.inactive_handler = self.inactive

    async def track_start(self, payload: wavelink.TrackStartEventPayload) -> None:
        """Log a play when Lavalink starts the audio, never at the request."""
        session = self._session_for(payload.player)
        if session is None:
            return
        logger.info(
            "Music: playing {!r} from {} in channel {}",
            payload.track.title,
            payload.track.source,
            session.voice_channel_id,
        )

    async def track_end(self, payload: wavelink.TrackEndEventPayload) -> None:
        session = self._session_for(payload.player)
        if session is not None:
            await advance(session, payload.reason)

    async def track_stuck(self, payload: wavelink.TrackStuckEventPayload) -> None:
        session = self._session_for(payload.player)
        if session is None:
            return
        logger.warning(
            "Music: {!r} stuck for {} ms in channel {}",
            payload.track.title,
            payload.threshold,
            session.voice_channel_id,
        )
        await recover(session)

    async def inactive(self, player: wavelink.Player) -> None:
        session = self._session_for(player)
        if session is not None:
            logger.info("Music: channel {} went idle", session.voice_channel_id)
            await self._close(session.voice_channel_id)

    def _session_for(self, player: wavelink.Player | None) -> MusicSession | None:
        if player is None:
            return None
        return self._sessions.get(player.channel.id)
