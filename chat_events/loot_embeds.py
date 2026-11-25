"""Build the Discord embeds for loot, loot key, clue, collection log and pet events."""

from __future__ import annotations

from typing import Any

import discord

from chat_events.broadcast_text import clean_text
from chat_events.wiki_images import item_image_url


def loot_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    item = clean_text(data.get("item_name", "Unknown item"))
    gp: int | None = data.get("coin_value")
    source = clean_text(data.get("source", "Unknown source"))
    gp_clause = f" ({gp:,} gp)" if gp is not None else ""
    embed = discord.Embed(
        description=f"**{player}** received **{item}**{gp_clause} from **{source}**",
        color=discord.Color.gold(),
    )
    embed.set_author(name="Loot Drop")
    embed.set_thumbnail(url=item_image_url(item))
    return embed


def loot_key_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    gp: int = data.get("coin_value", 0)
    embed = discord.Embed(
        description=f"**{player}** opened a loot key worth **{gp:,} gp**",
        color=discord.Color.gold(),
    )
    embed.set_author(name="Loot Key")
    embed.set_thumbnail(url=item_image_url("Loot key"))
    return embed


def clue_item_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    item = clean_text(data.get("item_name", "Unknown item"))
    gp: int | None = data.get("coin_value")
    gp_clause = f" ({gp:,} gp)" if gp is not None else ""
    embed = discord.Embed(
        description=(f"**{player}** received **{item}** from a clue scroll{gp_clause}"),
        color=discord.Color.gold(),
    )
    embed.set_author(name="Clue Scroll Reward")
    embed.set_thumbnail(url=item_image_url(item))
    return embed


def collection_log_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    item = clean_text(data.get("item_name", "Unknown item"))
    slots: int = data.get("log_slots", 0)
    slots_max: int = data.get("log_slots_max", 0)
    embed = discord.Embed(
        description=f"**{player}** added **{item}** to their collection log",
        color=discord.Color.og_blurple(),
    )
    embed.set_author(name="Collection Log")
    embed.set_footer(text=f"{slots}/{slots_max}")
    embed.set_thumbnail(url=item_image_url(item))
    return embed


def pet_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    pet_name: str | None = data.get("pet_name")
    description = (
        f"**{player}** received **{pet_name}**!"
        if pet_name
        else f"**{player}** received a pet!"
    )
    embed = discord.Embed(description=description, color=discord.Color.green())
    embed.set_author(name="Pet Drop!")
    if pet_name:
        embed.set_thumbnail(url=item_image_url(pet_name))
    return embed
