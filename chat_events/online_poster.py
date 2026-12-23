"""Post the online status message every 30 minutes, then clear the online set.

api-backend fills `foundry:clansocket:online` from `identity` and `LOGGED_IN` frames
(`app/services/clansocket/online.py`): account hash -> RSN, empty when hidden.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import discord
from loguru import logger
from valkey.asyncio import Valkey

from chat_events.online_status import online_view
from chat_events.rank_emojis import RankEmojis

ONLINE_KEY = "foundry:clansocket:online"
RANKS_KEY = "foundry:clansocket:ranks"
TITLE_RANKS_KEY = "foundry:clansocket:title_ranks"
INTERVAL_SECONDS = 30 * 60


def _text(value: object) -> str:
    return value.decode() if isinstance(value, bytes) else str(value or "")


@dataclass(frozen=True)
class OnlineWindow:
    members: list[tuple[str, str]]
    hidden: int
    title_ranks: dict[str, int]


async def take_online(valkey: Valkey) -> OnlineWindow:
    """The online set since the last take, read and cleared in one transaction."""
    async with valkey.pipeline(transaction=True) as pipe:
        pipe.hgetall(ONLINE_KEY)
        pipe.delete(ONLINE_KEY)
        pipe.hgetall(TITLE_RANKS_KEY)
        raw, _deleted, titles = await pipe.execute()
    rsns = sorted({_text(v) for v in raw.values() if _text(v)}, key=str.casefold)
    hidden = sum(1 for v in raw.values() if not _text(v))
    keys = [rsn.replace("\xa0", " ").strip().casefold() for rsn in rsns]
    ranks = await valkey.hmget(RANKS_KEY, keys) if keys else []  # type: ignore[misc]
    members = [(_text(rank), rsn) for rank, rsn in zip(ranks, rsns, strict=True)]
    title_ranks = {_text(k): int(v) for k, v in titles.items()}
    return OnlineWindow(members, hidden, title_ranks)


class OnlinePoster:
    def __init__(
        self,
        valkey: Valkey,
        channel: Callable[[], discord.abc.Messageable | None],
        emojis: Callable[[], RankEmojis],
        close_relay: Callable[[], Awaitable[None]],
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._valkey = valkey
        self._channel = channel
        self._emojis = emojis
        self._close_relay = close_relay
        self._clock = clock
        self._since = clock()

    async def run(self) -> None:
        """Post on a recursive 30-minute timer; a failed post waits for the next one."""
        while True:
            await asyncio.sleep(INTERVAL_SECONDS)
            try:
                await self.post()
            except Exception:
                logger.exception("Online status: the message was not posted")

    async def post(self) -> None:
        channel = self._channel()
        if channel is None:
            return
        window = await take_online(self._valkey)
        since, self._since = self._since, self._clock()
        if not window.members and not window.hidden:
            return
        view = online_view(
            window.members, window.hidden, window.title_ranks, self._emojis(), since
        )
        await self._close_relay()
        await channel.send(view=view, allowed_mentions=discord.AllowedMentions.none())
