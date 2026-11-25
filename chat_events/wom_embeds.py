"""Build the Discord embeds that answer the WiseOldMan clan chat commands."""

from __future__ import annotations

from typing import Any

import discord

from chat_events.lookups import (
    all_clue_tiers,
    resolve_boss,
    resolve_clue_tier,
    resolve_skill,
)
from chat_events.wiki_images import skill_icon_url


def _notice(description: str) -> discord.Embed:
    return discord.Embed(description=description, color=discord.Color.greyple())


def _display_rsn(rsn: str, player: dict[str, Any] | None) -> str:
    return (player.get("displayName") or rsn) if player else rsn


def _snapshot(player: dict[str, Any]) -> dict[str, Any]:
    return (player.get("latestSnapshot") or {}).get("data") or {}


def _rank_text(rank: int) -> str:
    return f"#{rank:,}" if rank > 0 else "Unranked"


def kc_embed(rsn: str, query: str, player: dict[str, Any] | None) -> discord.Embed:
    """Return the kill count embed for a boss query."""
    boss = resolve_boss(query)
    if boss is None:
        return _notice(f"No boss found matching **{query}**.")
    wom_key, display_name, wom_section = boss
    display_rsn = _display_rsn(rsn, player)
    if player is None:
        return _notice(f"**{display_rsn}** not found on WiseOldMan.")

    entry: dict[str, Any] = (_snapshot(player).get(wom_section) or {}).get(
        wom_key
    ) or {}
    # WiseOldMan counts activities as "score" and bosses as "kills".
    count_key = "score" if wom_section == "activities" else "kills"
    count: int = entry.get(count_key) or -1
    rank: int = entry.get("rank") or -1
    ehb: float = entry.get("ehb") or 0.0

    embed = discord.Embed(color=discord.Color.dark_gold())
    embed.set_author(name=f"{display_name} KC - {display_rsn}")
    if count < 0:
        embed.description = "No kills recorded on WiseOldMan."
        embed.color = discord.Color.greyple()
    else:
        embed.add_field(name="Kill Count", value=f"{count:,}", inline=True)
        embed.add_field(name="Rank", value=_rank_text(rank), inline=True)
        if ehb > 0:
            embed.add_field(name="EHB", value=f"{ehb:.1f} hrs", inline=True)
    embed.set_footer(text="WiseOldMan")
    return embed


def clue_embed(rsn: str, query: str, player: dict[str, Any] | None) -> discord.Embed:
    """Return the clue count embed. The 'total'/'all' tier shows each tier."""
    display_rsn = _display_rsn(rsn, player)
    if player is None:
        return _notice(f"**{display_rsn}** not found on WiseOldMan.")
    tier = resolve_clue_tier(query)
    if tier is None:
        return _notice(f"No clue tier found matching **{query}**.")

    wom_key, display_name = tier
    activities: dict[str, Any] = _snapshot(player).get("activities") or {}
    embed = discord.Embed(color=discord.Color.from_rgb(139, 90, 43))
    embed.set_footer(text="WiseOldMan")
    if wom_key == "clue_scrolls_all":
        embed.set_author(name=f"Clue Scrolls - {display_rsn}")
        for tier_key, tier_label in all_clue_tiers():
            score: int = (activities.get(tier_key) or {}).get("score") or 0
            value = f"{score:,}" if score > 0 else "0"
            embed.add_field(name=tier_label, value=value, inline=True)
        return embed

    embed.set_author(name=f"{display_name} - {display_rsn}")
    data: dict[str, Any] = activities.get(wom_key) or {}
    score = data.get("score") or -1
    rank: int = data.get("rank") or -1
    if score < 0:
        embed.description = "No clues recorded on WiseOldMan."
        embed.color = discord.Color.greyple()
    else:
        embed.add_field(name="Count", value=f"{score:,}", inline=True)
        embed.add_field(name="Rank", value=_rank_text(rank), inline=True)
    return embed


def level_embed(rsn: str, query: str, player: dict[str, Any] | None) -> discord.Embed:
    """Return the skill level embed for a skill query."""
    skill_key = resolve_skill(query)
    if skill_key is None:
        return _notice(f"No skill found matching **{query}**.")
    display_skill = skill_key.capitalize()
    display_rsn = _display_rsn(rsn, player)
    if player is None:
        return _notice(f"**{display_rsn}** not found on WiseOldMan.")

    skill: dict[str, Any] = (_snapshot(player).get("skills") or {}).get(skill_key) or {}
    level: int = skill.get("level") or -1
    xp: int = skill.get("experience") or -1
    rank: int = skill.get("rank") or -1

    embed = discord.Embed(color=discord.Color.blue())
    embed.set_author(name=f"{display_skill} - {display_rsn}")
    embed.set_thumbnail(url=skill_icon_url(display_skill))
    if level < 0:
        embed.description = "No data on WiseOldMan."
        embed.color = discord.Color.greyple()
    else:
        embed.add_field(name="Level", value=str(level), inline=True)
        embed.add_field(name="Rank", value=_rank_text(rank), inline=True)
        if xp >= 0:
            embed.add_field(name="XP", value=f"{xp:,}", inline=True)
    embed.set_footer(text="WiseOldMan")
    return embed
