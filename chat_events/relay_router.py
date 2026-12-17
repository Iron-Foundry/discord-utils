"""Route each clan stream event to its relay container, closing the other one first.

A member line, from the game or from Discord, joins the game chat container, a chat command answers in its own
message, and a clan event joins the E1 event container. Whichever container the
event does not join closes, so each container holds one unbroken run.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import discord
from loguru import logger
from valkey.asyncio import Valkey

from chat_events.broadcast_text import clean_text
from chat_events.chat_commands import answer_chat_command, chat_command
from chat_events.event_art import ArtLookup
from chat_events.event_container import EventEntry, events_view, needs_new_event
from chat_events.event_messages import event_entry, roster_rank
from chat_events.final_stats.post import FinalStatsError, post_final_stats
from chat_events.metric_names import MetricIndex
from chat_events.rank_emojis import RankEmojis
from chat_events.relay_container import game_chat_view, needs_new, relay_line
from chat_events.relay_stream import ChannelGetter, RelayStream


class RelayRouter:
    def __init__(
        self,
        channel: ChannelGetter,
        valkey: Valkey,
        api_url: str,
        emojis: Callable[[], RankEmojis],
        load_names: Callable[[], Awaitable[MetricIndex]],
    ) -> None:
        self._valkey = valkey
        self._emojis = emojis
        self._load_names = load_names
        self._api_url = api_url
        self._art = ArtLookup(api_url)
        self.game_stream = RelayStream[str](channel, game_chat_view, needs_new)
        self.event_stream = RelayStream[EventEntry](
            channel, events_view, needs_new_event
        )

    async def close_all(self) -> None:
        await self.game_stream.close()
        await self.event_stream.close()

    async def chat(
        self, data: dict[str, Any], channel: discord.TextChannel | discord.Thread
    ) -> None:
        command = chat_command(data)
        if command is not None:
            await self.close_all()
            await answer_chat_command(command, channel, self._load_names)
            return
        player = clean_text(data.get("player_name", data.get("sender", "Unknown")))
        rank = data.get("rank") or await roster_rank(self._valkey, player)
        line = relay_line(
            self._emojis().markup(rank), player, data.get("raw_message", "")
        )
        await self.add_chat_line(line)

    async def add_chat_line(self, line: str) -> None:
        """Put a game or Discord chat line in the game chat container."""
        await self.event_stream.close()
        await self.game_stream.add(line)

    async def event(
        self,
        event_type: str,
        data: dict[str, Any],
        channel: discord.TextChannel | discord.Thread,
    ) -> None:
        entry = await event_entry(
            event_type, data, self._valkey, self._art, self._emojis()
        )
        if event_type == "hcim_death" and entry.player:
            await self.close_all()
            try:
                await post_final_stats(
                    channel,
                    entry,
                    entry.player,
                    self._api_url,
                    self._art,
                    self._load_names,
                )
                return
            except FinalStatsError:
                logger.exception(
                    "Final Stats failed for {}; posting the line", entry.player
                )
        await self.game_stream.close()
        await self.event_stream.add(entry)
