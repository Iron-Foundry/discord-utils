"""Post a line in the events channel when a member's in-game chat connects or leaves."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Callable
from typing import Any

import discord
from loguru import logger
from valkey.asyncio import Valkey

PRESENCE_CHANNEL = "foundry:ws_presence"


async def _post_presence(
    client: discord.Client, channel_id: int | None, data: dict[str, Any]
) -> None:
    if not channel_id:
        return
    channel = client.get_channel(channel_id)
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        return
    if data.get("hide_presence_notifications"):
        return
    user_id: int = data["discord_user_id"]
    verb = "connected to" if data.get("event") == "connect" else "disconnected from"
    await channel.send(
        f"<@{user_id}> {verb} the in-game clan chat.",
        allowed_mentions=discord.AllowedMentions(users=False),
    )


async def relay_presence(
    client: discord.Client, valkey_uri: str, channel_id: Callable[[], int | None]
) -> None:
    """Relay presence events until cancelled, and reconnect when the link drops."""
    while True:
        sub = Valkey.from_url(valkey_uri, socket_timeout=None)
        try:
            async with sub.pubsub() as ps:
                await ps.subscribe(PRESENCE_CHANNEL)
                logger.info("ChatEventsService: subscribed to {}", PRESENCE_CHANNEL)
                async for raw in ps.listen():
                    if raw["type"] != "message":
                        continue
                    try:
                        data = json.loads(raw["data"])
                        await _post_presence(client, channel_id(), data)
                    except Exception as exc:
                        logger.warning(
                            "ChatEventsService: presence handler error: {}", exc
                        )
        except asyncio.CancelledError:
            await sub.aclose()
            return
        except Exception as exc:
            logger.warning(
                "ChatEventsService: presence subscriber lost ({}), reconnecting in 5s",
                exc,
            )
            await sub.aclose()
            await asyncio.sleep(5)
