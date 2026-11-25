from __future__ import annotations

import asyncio
from typing import Any

import discord
from loguru import logger
from valkey.asyncio import Valkey

from chat_events.broadcast_embeds import build_embed
from chat_events.broadcast_text import clean_text
from chat_events.chat_commands import answer_chat_command
from chat_events.event_stream import ClanEventStream
from chat_events.models import ClanEventsConfig
from chat_events.presence import relay_presence
from chat_events.repository import PgChatEventsRepository
from core.service_base import Service

_ANSI_RESET = "\u001b[0m"
_CHAT_COLORS = (
    "\u001b[1;31m",  # red
    "\u001b[1;32m",  # green
    "\u001b[1;33m",  # gold
    "\u001b[1;34m",  # light blue
    "\u001b[1;35m",  # pink
    "\u001b[1;36m",  # teal
)


class ChatEventsService(Service):
    """Consumes clan events from Valkey and posts Discord embeds."""

    def __init__(
        self,
        guild: discord.Guild,
        repo: PgChatEventsRepository,
        valkey: Valkey,
        valkey_uri: str,
        client: discord.Client,
    ) -> None:
        self._guild = guild
        self._repo = repo
        self._valkey = valkey
        self._stream = ClanEventStream(valkey, self._dispatch)
        self._valkey_uri = valkey_uri
        self._client = client
        self._config: ClanEventsConfig | None = None
        self._consumer_task: asyncio.Task[None] | None = None
        self._presence_task: asyncio.Task[None] | None = None
        self._chat_color_index: int = 0

    async def initialize(self) -> None:
        """Load config, ensure tables, and create the consumer group."""
        await self._repo.ensure_tables()
        self._config = await self._repo.get_config(self._guild.id)
        if self._config is None:
            self._config = ClanEventsConfig(guild_id=self._guild.id)
        await self._stream.ensure_group()
        logger.info("ChatEventsService: initialized")

    async def post_ready(self) -> None:
        """Start the background stream consumer after the bot is connected."""
        self._consumer_task = asyncio.create_task(
            self._stream.consume(), name="clan-events-consumer"
        )
        self._presence_task = asyncio.create_task(
            relay_presence(self._client, self._valkey_uri, lambda: self.channel_id),
            name="ws-presence-subscriber",
        )
        logger.info("ChatEventsService: consumer task started")

    async def resolve_sender(
        self, user: discord.Member | discord.User
    ) -> tuple[str, str | None]:
        """Return (sender_name, clan_rank).

        sender_name is the linked RSN when available, otherwise the Discord
        display name. clan_rank is None when no profile or rank is stored.
        """
        info = await self._repo.get_sender_info(user.id)
        if info:
            return info
        fallback = user.display_name if isinstance(user, discord.Member) else user.name
        return fallback, None

    async def set_channel(self, channel_id: int) -> None:
        """Persist the configured Discord channel."""
        if self._config is None:
            raise RuntimeError("ChatEventsService: config not loaded")
        self._config.channel_id = channel_id
        await self._repo.save_config(self._config)

    @property
    def channel_id(self) -> int | None:
        """The configured channel ID, or None if not set."""
        return self._config.channel_id if self._config else None

    async def _dispatch(self, event_type: str, data: dict[str, Any]) -> None:
        if not self._config or not self._config.channel_id:
            logger.warning(
                "ChatEventsService: no channel configured, dropping '{}' event"
                " - run /chatevents setchannel",
                event_type,
            )
            return

        channel = self._guild.get_channel_or_thread(self._config.channel_id)
        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            logger.warning(
                "ChatEventsService: configured channel {} not found or not a text channel/thread",
                self._config.channel_id,
            )
            return

        if event_type == "chat":
            if not await answer_chat_command(data, channel):
                await channel.send(
                    self._chat_message(data),
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            return
        embed = build_embed(event_type, data)
        if embed:
            await channel.send(embed=embed)

    def _chat_message(self, data: dict[str, Any]) -> str:
        player = clean_text(data.get("player_name", data.get("sender", "Unknown")))
        message = data.get("raw_message", "").replace("`", "")
        color = _CHAT_COLORS[self._chat_color_index % len(_CHAT_COLORS)]
        self._chat_color_index += 1
        return f"```ansi\n{color}{player}{_ANSI_RESET}: {message}\n```"
