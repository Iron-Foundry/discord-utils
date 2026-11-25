"""Build the Discord embeds for membership, coffer and unrecognised events."""

from __future__ import annotations

from typing import Any

import discord

from chat_events.broadcast_text import clean_text, strip_broadcast
from chat_events.wiki_images import rank_image_url


def new_member_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    rank: str | None = data.get("rank")
    embed = discord.Embed(
        description=f"**{player}** has joined the clan",
        color=discord.Color.teal(),
    )
    embed.set_author(name="New Member")
    if rank:
        embed.set_thumbnail(url=rank_image_url(rank))
    return embed


def left_clan_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    rank: str | None = data.get("rank")
    embed = discord.Embed(
        description=f"**{player}** has left the clan",
        color=discord.Color.light_grey(),
    )
    embed.set_author(name="Member Left")
    if rank:
        embed.set_thumbnail(url=rank_image_url(rank))
    return embed


def expelled_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    expelled_by = clean_text(data.get("expelled_by", "Unknown"))
    rank: str | None = data.get("rank")
    embed = discord.Embed(
        description=f"**{player}** was expelled from the clan by **{expelled_by}**",
        color=discord.Color.dark_red(),
    )
    embed.set_author(name="Member Expelled")
    if rank:
        embed.set_thumbnail(url=rank_image_url(rank))
    return embed


def coffer_donation_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    amount: int = data.get("amount", 0)
    embed = discord.Embed(
        description=f"**{player}** deposited **{amount:,} gp** into the coffer",
        color=discord.Color.teal(),
    )
    embed.set_author(name="Coffer Donation")
    return embed


def coffer_withdrawal_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    amount: int = data.get("amount", 0)
    embed = discord.Embed(
        description=f"**{player}** withdrew **{amount:,} gp** from the coffer",
        color=discord.Color.orange(),
    )
    embed.set_author(name="Coffer Withdrawal")
    return embed


def unknown_embed(data: dict[str, Any]) -> discord.Embed:
    raw = strip_broadcast(data.get("raw_message", ""))
    embed = discord.Embed(
        description=raw or "*(empty)*",
        color=discord.Color.greyple(),
    )
    embed.set_author(name="Unrecognised Broadcast")
    return embed
