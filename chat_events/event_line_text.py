"""The parts every clan event line is built from: the line itself, bold, gp and time."""

from __future__ import annotations

from dataclasses import dataclass

from discord.utils import escape_markdown


@dataclass(frozen=True)
class EventLine:
    kind: str
    line: str


def bold(value: object) -> str:
    return f"**{escape_markdown(str(value))}**"


def gp(value: object) -> str:
    return f"{int(value):,} gp" if isinstance(value, int) else ""


def format_time(seconds: float) -> str:
    """A duration as M:SS or H:MM:SS, with centiseconds when present."""
    total = int(seconds)
    cs = round((seconds - total) * 100)
    h, remainder = divmod(total, 3600)
    m, s = divmod(remainder, 60)
    base = f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"
    return f"{base}.{cs:02}" if cs else base
