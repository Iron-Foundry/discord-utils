"""The Discord icon emoji that opens a relay line sent from Discord to the game."""

from __future__ import annotations

from pathlib import Path

import discord
from loguru import logger

from chat_events.rank_emoji_sync import png_bytes

EMOJI_NAME = "discord"
ICON = Path(__file__).parent / "assets" / "discord_icon.webp"


async def _emoji_id(bot: discord.Client) -> int:
    for emoji in await bot.fetch_application_emojis():
        if emoji.name == EMOJI_NAME:
            return emoji.id
    png = png_bytes(ICON.read_bytes())
    return (await bot.create_application_emoji(name=EMOJI_NAME, image=png)).id


async def sync_discord_emoji(bot: discord.Client) -> str:
    """`<:discord:id>` and a space, uploading the icon when the application lacks it.

    A failed fetch or upload gives an empty string, so the line shows with no icon.
    """
    try:
        return f"<:{EMOJI_NAME}:{await _emoji_id(bot)}> "
    except discord.HTTPException:
        logger.exception("Discord emoji not ready")
        return ""
