"""Pick and build the Discord embed for a clan event type."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import discord
from loguru import logger

from chat_events import clan_embeds, loot_embeds, progress_embeds
from chat_events.broadcast_text import is_leagues
from chat_events.wiki_images import LEAGUES_ICON_URL

_BUILDERS: dict[str, Callable[[dict[str, Any]], discord.Embed]] = {
    "loot": loot_embeds.loot_embed,
    "levelup": progress_embeds.levelup_embed,
    "achievement": progress_embeds.achievement_embed,
    "pet": loot_embeds.pet_embed,
    "new_member": clan_embeds.new_member_embed,
    "xpmilestone": progress_embeds.xpmilestone_embed,
    "collection_log": loot_embeds.collection_log_embed,
    "loot_key": loot_embeds.loot_key_embed,
    "clue_item": loot_embeds.clue_item_embed,
    "pk": progress_embeds.pk_embed,
    "personal_best": progress_embeds.personal_best_embed,
    "left_clan": clan_embeds.left_clan_embed,
    "expelled": clan_embeds.expelled_embed,
    "coffer_donation": clan_embeds.coffer_donation_embed,
    "coffer_withdrawal": clan_embeds.coffer_withdrawal_embed,
    "hcim_death": progress_embeds.hcim_death_embed,
    "unknown": clan_embeds.unknown_embed,
}


def build_embed(event_type: str, data: dict[str, Any]) -> discord.Embed | None:
    """Return the embed for the event, or None for an unhandled event type."""
    builder = _BUILDERS.get(event_type)
    if builder is None:
        logger.warning(
            "ChatEventsService: unhandled event type '{}', data={}",
            event_type,
            data,
        )
        return None
    embed = builder(data)
    if is_leagues(data):
        embed.set_footer(text="Leagues World", icon_url=LEAGUES_ICON_URL)
    return embed
