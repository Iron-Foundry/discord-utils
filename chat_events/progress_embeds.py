"""Build the Discord embeds for level, XP, achievement, PB, PK and HCIM events."""

from __future__ import annotations

from typing import Any

import discord

from chat_events.broadcast_text import clean_text
from chat_events.wiki_images import HCIM_BADGE_URL, quest_scroll_url, skill_icon_url


def format_time(seconds: float) -> str:
    """Return a duration as M:SS or H:MM:SS, with centiseconds when present."""
    total = int(seconds)
    cs = round((seconds - total) * 100)
    h, remainder = divmod(total, 3600)
    m, s = divmod(remainder, 60)
    base = f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"
    return f"{base}.{cs:02}" if cs else base


def levelup_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    skill = clean_text(data.get("skill", "Unknown skill"))
    level = data.get("new_level", "?")
    embed = discord.Embed(
        description=f"**{player}** reached level **{level} {skill}**",
        color=discord.Color.blue(),
    )
    embed.set_author(name="Level Up!")
    embed.set_thumbnail(url=skill_icon_url(skill))
    return embed


def xpmilestone_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    skill = clean_text(data.get("skill", "Unknown skill"))
    xp: int = data.get("xp", 0)
    embed = discord.Embed(
        description=f"**{player}** reached **{xp:,} XP** in **{skill}**",
        color=discord.Color.blue(),
    )
    embed.set_author(name="XP Milestone")
    embed.set_thumbnail(url=skill_icon_url(skill))
    return embed


def achievement_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    name = clean_text(data.get("name", "Unknown achievement"))
    embed = discord.Embed(
        description=f"**{player}** completed **{name}**",
        color=discord.Color.purple(),
    )
    embed.set_author(name="Achievement Unlocked")
    embed.set_image(url=quest_scroll_url(name))
    return embed


def personal_best_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    activity = clean_text(data.get("activity", "Unknown activity"))
    time_seconds: float = data.get("time_seconds", 0.0)
    variant: str | None = data.get("variant")
    activity_label = f"{activity} ({variant})" if variant else activity
    embed = discord.Embed(
        description=(
            f"**{player}** set a new **{activity_label}** PB:"
            f" **{format_time(time_seconds)}**"
        ),
        color=discord.Color.green(),
    )
    embed.set_author(name="Personal Best")
    return embed


def pk_embed(data: dict[str, Any]) -> discord.Embed:
    winner = clean_text(data.get("winner", "Unknown"))
    loser = clean_text(data.get("loser", "Unknown"))
    gp: int | None = data.get("gp_exchanged")
    gp_clause = f" and looted **{gp:,} gp**" if gp is not None else ""
    embed = discord.Embed(
        description=f"**{winner}** defeated **{loser}**{gp_clause}",
        color=discord.Color.red(),
    )
    embed.set_author(name="PK")
    return embed


def hcim_death_embed(data: dict[str, Any]) -> discord.Embed:
    player = clean_text(data.get("player_name", "Unknown"))
    embed = discord.Embed(
        description=(f"**{player}** has died and lost their Hardcore Ironman status"),
        color=discord.Color.dark_red(),
    )
    embed.set_author(name="Hardcore Ironman Death")
    embed.set_thumbnail(url=HCIM_BADGE_URL)
    return embed
