"""A member's relay channel message: refused without a linked RSN, else sent to the game.

The bot removes the member's message either way. A linked member's message goes to
the game through api-backend and is reposted in the game chat container, with the
Discord icon in place of a rank icon.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import discord
from loguru import logger

from chat_events.relay_container import relay_line

if TYPE_CHECKING:
    from chat_events.service import ChatEventsService

IMAGE_ONLY = "Posted an image"
REFUSAL = (
    "Your message to the clan chat was not sent. "
    "Link your RuneScape name on the Iron Foundry site first."
)


async def _remove(message: discord.Message) -> None:
    try:
        await message.delete()
    except discord.HTTPException:
        logger.exception("Relay message {} not removed", message.id)


async def _tell(user: discord.User | discord.Member, text: str) -> None:
    try:
        await user.send(text)
    except discord.HTTPException:
        logger.info("Relay refusal not sent to {}: direct messages closed", user.id)


async def relay_member_message(
    service: ChatEventsService, message: discord.Message
) -> None:
    """Refuse an unlinked sender, or send the message to the game and repost it."""
    info = await service.sender_info(message.author.id)
    await _remove(message)
    if info is None:
        await _tell(message.author, REFUSAL)
        return
    rsn, rank = info
    text = message.content or IMAGE_ONLY
    guild_id = message.guild.id if message.guild else 0
    payload = {
        "sender": rsn,
        "rank": rank,
        "message": text,
        "guild_id": guild_id,
        "message_id": message.id,
    }
    await service.publish_to_game(json.dumps(payload))
    await service.router.add_chat_line(relay_line(service.discord_emoji, rsn, text))
