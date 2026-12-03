"""A stand-in for a wavelink player that records what a session asked of it."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, cast

import wavelink

BOT_ID = 555


class FakePlayer:
    """Records what the session asked Lavalink to do."""

    def __init__(self) -> None:
        self.node = cast(wavelink.Node, object())
        self.client = SimpleNamespace(user=SimpleNamespace(id=BOT_ID))
        self.played: list[str] = []
        self.playing = False
        self.position = 0
        self.volume: int | None = None
        self.paused: bool | None = None
        self.stopped = False

    async def play(self, playable: Any, volume: int | None = None, **_: Any) -> Any:
        self.played.append(playable.identifier)
        self.playing = True
        self.volume = volume
        return playable

    async def stop(self, *, force: bool = True) -> None:
        self.stopped = True
        self.playing = False

    async def pause(self, value: bool, /) -> None:
        self.paused = value

    async def seek(self, position: int = 0, /) -> None:
        self.position = position

    async def set_volume(self, value: int = 100, /) -> None:
        self.volume = value
