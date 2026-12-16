"""Send and edit one relay container, at most one Discord edit every 3 seconds.

Lines join the open container; a pending flush sends them in one edit. A full or
minute-old container closes and the line opens a new one. A flush that finds new
lines when it ends schedules the next flush, so edits never pile up.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import Callable
from pathlib import Path

import discord
from loguru import logger

from chat_events.relay_container import LOGO_FILE, OpenContainer

EDIT_GAP_SECONDS = 3.0

ChannelGetter = Callable[[], "discord.abc.Messageable | None"]


class RelayStream[T]:
    def __init__(
        self,
        channel: ChannelGetter,
        build_view: Callable[[OpenContainer[T]], discord.ui.LayoutView],
        needs_new: Callable[[OpenContainer[T], float, T], bool],
        logo: Path | None = None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self._channel = channel
        self._build_view = build_view
        self._needs_new = needs_new
        self._logo = logo
        self._clock = clock
        self._open: OpenContainer[T] | None = None
        self._message: discord.Message | None = None
        self._dirty = False
        self._last_edit = 0.0
        self._flush_task: asyncio.Task[None] | None = None
        self._lock = asyncio.Lock()

    @property
    def is_open(self) -> bool:
        return self._open is not None

    async def add(self, entry: T) -> None:
        """Put the entry in the open container, opening a new one when needed."""
        now = self._clock()
        open_one = self._open
        if open_one is None or self._needs_new(open_one, now, entry):
            await self.close()
            open_one = OpenContainer[T](started_at=now)
            self._open = open_one
        open_one.lines.append(entry)
        self._dirty = True
        self._schedule()

    async def close(self) -> None:
        """Send the open container's last lines and start the next line in a new one."""
        if self._flush_task is not None and not self._flush_task.done():
            self._flush_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._flush_task
        if self._dirty:
            await asyncio.sleep(self._wait())
            await self._flush()
        self._open, self._message = None, None

    def _wait(self) -> float:
        return max(0.0, self._last_edit + EDIT_GAP_SECONDS - self._clock())

    def _schedule(self) -> None:
        if self._flush_task is None or self._flush_task.done():
            self._flush_task = asyncio.create_task(self._flush_later())

    async def _flush_later(self) -> None:
        await asyncio.sleep(self._wait())
        await self._flush()
        if self._dirty:
            self._flush_task = asyncio.create_task(self._flush_later())

    async def _flush(self) -> None:
        async with self._lock:
            channel = self._channel()
            if not self._dirty or self._open is None or channel is None:
                return
            self._dirty = False
            view = self._build_view(self._open)
            try:
                await self._send_or_edit(channel, view)
            except discord.HTTPException:
                logger.exception("Relay container not sent")
            finally:
                self._last_edit = self._clock()

    async def _send_or_edit(
        self, channel: discord.abc.Messageable, view: discord.ui.LayoutView
    ) -> None:
        if self._message is not None:
            await self._message.edit(view=view)
            return
        none = discord.AllowedMentions.none()
        if self._logo is None:
            self._message = await channel.send(view=view, allowed_mentions=none)
            return
        logo = discord.File(self._logo, filename=LOGO_FILE)
        self._message = await channel.send(view=view, file=logo, allowed_mentions=none)
