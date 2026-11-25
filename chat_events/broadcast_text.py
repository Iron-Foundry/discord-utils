"""Remove the OSRS markup from the text that a clan event carries."""

from __future__ import annotations

import re
from typing import Any

_IMG_TAG_RE = re.compile(r"<img=\d+>\s*")
_CA_ID_RE = re.compile(r"CA_ID:\d+\|")
_LEAGUES_IMG_TAG_RE = re.compile(r"<img=22>")


def clean_text(value: str | None) -> str:
    """Return the value without OSRS image tags such as ``<img=2>``."""
    if not value:
        return ""
    return _IMG_TAG_RE.sub("", value).strip()


def strip_broadcast(value: str | None) -> str:
    """Return a raw broadcast without its CA_ID prefix and image tags."""
    if not value:
        return ""
    value = _CA_ID_RE.sub("", value)
    value = _IMG_TAG_RE.sub("", value)
    return value.strip()


def is_leagues(data: dict[str, Any]) -> bool:
    """Return True when the event comes from a Leagues world."""
    if data.get("is_league_world"):
        return True
    raw: str = data.get("raw_message") or ""
    return bool(_LEAGUES_IMG_TAG_RE.search(raw))
