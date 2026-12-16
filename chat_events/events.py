from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from loguru import logger

from chat_events.discord_relay import relay_member_message

if TYPE_CHECKING:
    from chat_events.service import ChatEventsService
    from core.discord_client import DiscordClient


def register(service: ChatEventsService, client: DiscordClient) -> None:
    """Register an on_message listener that sends relay channel messages to the game."""

    async def on_message(message: discord.Message) -> None:
        if message.author.bot or not service.channel_id:
            return
        if message.channel.id != service.channel_id:
            return
        try:
            await relay_member_message(service, message)
        except Exception:
            logger.exception("ChatEvents: relay message {} failed", message.id)

    client.add_listener(on_message, "on_message")
