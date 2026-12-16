from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import discord
from loguru import logger
from valkey.asyncio import Valkey

from chat_events.event_stream import ClanEventStream
from chat_events.models import ClanEventsConfig
from chat_events.online_poster import OnlinePoster
from chat_events.rank_emoji_sync import sync_rank_emojis
from chat_events.rank_emojis import RankEmojis, rank_emojis
from chat_events.relay_container import discord_chat_view, needs_new
from chat_events.relay_router import RelayRouter
from chat_events.relay_stream import RelayStream
from chat_events.repository import PgChatEventsRepository
from core.service_base import Service

LOGO = Path(__file__).parent / "assets" / "discord_to_osrs.webp"
ROSTER_RANKS_KEY = "foundry:clansocket:ranks"


class ChatEventsService(Service):
    """Consumes clan events from Valkey and posts them to the relay channel."""

    def __init__(
        self,
        guild: discord.Guild,
        repo: PgChatEventsRepository,
        valkey: Valkey,
        client: discord.Client,
        api_url: str,
    ) -> None:
        self._guild = guild
        self._repo = repo
        self._valkey = valkey
        self._stream = ClanEventStream(valkey, self._dispatch)
        self._client = client
        self._api_url = api_url
        self._config: ClanEventsConfig | None = None
        self._consumer_task: asyncio.Task[None] | None = None
        self.rank_emojis: RankEmojis = rank_emojis([])
        self.router = RelayRouter(
            self._relay_channel,
            valkey,
            api_url,
            lambda: self.rank_emojis,
            repo.get_metric_index,
        )
        self._online_task: asyncio.Task[None] | None = None
        self.online_poster = OnlinePoster(
            valkey,
            self._relay_channel,
            lambda: self.rank_emojis,
            self.router.close_all,
        )
        self.discord_stream = RelayStream[str](
            self._relay_channel, discord_chat_view, needs_new, LOGO
        )

    async def initialize(self) -> None:
        """Load config, ensure tables, and create the consumer group."""
        await self._repo.ensure_tables()
        self._config = await self._repo.get_config(self._guild.id)
        if self._config is None:
            self._config = ClanEventsConfig(guild_id=self._guild.id)
        await self._stream.ensure_group()
        logger.info("ChatEventsService: initialized")

    async def post_ready(self) -> None:
        """Ready the rank emojis, then start the stream consumer."""
        await self._load_rank_emojis()
        self._consumer_task = asyncio.create_task(
            self._stream.consume(), name="clan-events-consumer"
        )
        self._online_task = asyncio.create_task(
            self.online_poster.run(), name="online-status-poster"
        )
        logger.info("ChatEventsService: consumer task started")

    async def _load_rank_emojis(self) -> None:
        try:
            roster = await self._valkey.hvals(ROSTER_RANKS_KEY)  # type: ignore[misc]
            ranks = await self._repo.known_ranks()
            ranks |= {r.decode() if isinstance(r, bytes) else str(r) for r in roster}
            self.rank_emojis = await sync_rank_emojis(
                self._client, self._api_url, ranks
            )
        except Exception:
            # The relay still runs; its lines show no rank icon.
            logger.exception("ChatEventsService: rank emojis not loaded")

    async def sender_info(self, discord_user_id: int) -> tuple[str, str | None] | None:
        """(rsn, clan_rank) of a linked member, or None when no RSN is linked."""
        return await self._repo.get_sender_info(discord_user_id)

    async def publish_to_game(self, payload: str) -> None:
        """Hand a relay message to api-backend, which sends it to the game chat."""
        await self._valkey.publish("foundry:discord_chat", payload)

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

    def _relay_channel(self) -> discord.TextChannel | discord.Thread | None:
        if not self.channel_id:
            return None
        channel = self._guild.get_channel_or_thread(self.channel_id)
        return (
            channel
            if isinstance(channel, (discord.TextChannel, discord.Thread))
            else None
        )

    async def _dispatch(self, event_type: str, data: dict[str, Any]) -> None:
        channel = self._relay_channel()
        if channel is None:
            logger.warning(
                "ChatEventsService: no usable relay channel, dropping '{}' event"
                " - run /chatevents setchannel",
                event_type,
            )
            return
        if event_type == "chat":
            await self.router.chat(data, channel)
        else:
            await self.router.event(event_type, data, channel)
