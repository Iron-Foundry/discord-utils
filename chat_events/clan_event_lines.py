"""The lines of the clan events that are not a drop or progress: membership, coffer,
PK, a hardcore death and the league events."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from chat_events.event_line_text import EventLine, bold, gp


def _pk(d: dict[str, Any]) -> EventLine:
    exchanged = d.get("gp_exchanged")
    if d.get("death"):
        lost = f" and lost {bold(gp(exchanged))}" if isinstance(exchanged, int) else ""
        return EventLine("PK death", f"was defeated by {bold(d.get('winner'))}{lost}")
    looted = f" and looted {bold(gp(exchanged))}" if isinstance(exchanged, int) else ""
    return EventLine("PK", f"defeated {bold(d.get('loser'))}{looted}")


def _donation(d: dict[str, Any]) -> EventLine:
    return EventLine(
        "Coffer donation", f"deposited {bold(gp(d.get('amount')))} into the coffer"
    )


def _withdrawal(d: dict[str, Any]) -> EventLine:
    return EventLine(
        "Coffer withdrawal", f"withdrew {bold(gp(d.get('amount')))} from the coffer"
    )


def _expelled(d: dict[str, Any]) -> EventLine:
    by = bold(d.get("expelled_by"))
    return EventLine("Member expelled", f"was expelled from the clan by {by}")


CLAN_LINES: dict[str, Callable[[dict[str, Any]], EventLine]] = {
    "pk": _pk,
    "new_member": lambda _d: EventLine("New member", "joined the clan"),
    "left_clan": lambda _d: EventLine("Member left", "left the clan"),
    "expelled": _expelled,
    "coffer_donation": _donation,
    "coffer_withdrawal": _withdrawal,
    "hcim_death": lambda _d: EventLine(
        "Hardcore death", "died and lost Hardcore Ironman status"
    ),
    "league_relic": lambda d: EventLine(
        "League relic", f"unlocked a tier {bold(d.get('tier'))} relic"
    ),
    "league_rank": lambda d: EventLine(
        "League rank", f"reached the {bold(d.get('rank'))} league rank"
    ),
    "league_area": lambda d: EventLine(
        "League area", f"unlocked league area {bold(d.get('area_count'))}"
    ),
}
