"""The clan chat relay to Discord. No Valkey, no Discord connection."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord

from chat_events.models import ClanEventsConfig
from chat_events.service import ChatEventsService


async def test_relayed_chat_pings_nobody() -> None:
    channel = MagicMock(spec=discord.TextChannel)
    channel.send = AsyncMock()
    guild = MagicMock(spec=discord.Guild)
    guild.get_channel_or_thread.return_value = channel
    service = ChatEventsService(
        guild, MagicMock(), MagicMock(), "redis://unused", MagicMock()
    )
    service._config = ClanEventsConfig(guild_id=1, channel_id=2)

    data = {"player_name": "X", "raw_message": "@everyone <@123> <@&456>"}
    await service._dispatch("chat", data)

    mentions = channel.send.await_args.kwargs["allowed_mentions"]
    assert mentions.to_dict() == discord.AllowedMentions.none().to_dict()
