"""Find a WOM metric by any of its aliases, from the shared wom_metric_names rows.

The rows come from api-backend's sync job. A row whose metric the installed
wom.py does not know is left out, because a WOM snapshot read by this bot has
no entry for it. The `!kc` lookup searches bosses and activities, `!level`
skills, and `!clues` the clue tiers.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from wom import Metric

SECTIONS = {"boss": "bosses", "activity": "activities", "skill": "skills"}
CLUE_PREFIX = "clue_scrolls_"
CLUE_ALL = "clue_scrolls_all"


@dataclass(frozen=True)
class MetricName:
    metric: str
    kind: str
    display_name: str
    aliases: tuple[str, ...]

    @property
    def section(self) -> str:
        """The WOM snapshot section that holds this metric."""
        return SECTIONS[self.kind]


@dataclass(frozen=True)
class MetricIndex:
    """Every known metric in wom.py's order, with a lookup per command."""

    names: tuple[MetricName, ...]

    def _find(self, query: str, wanted: Iterable[MetricName]) -> MetricName | None:
        key = query.strip().casefold()
        return next((n for n in wanted if key in n.aliases), None)

    def boss(self, query: str) -> MetricName | None:
        wanted = (
            n
            for n in self.names
            if n.kind in ("boss", "activity") and not n.metric.startswith(CLUE_PREFIX)
        )
        return self._find(query, wanted)

    def skill(self, query: str) -> MetricName | None:
        return self._find(query, (n for n in self.names if n.kind == "skill"))

    def clue_tier(self, query: str) -> MetricName | None:
        return self._find(query, self._clue_tiers())

    def single_clue_tiers(self) -> list[MetricName]:
        """Beginner to master, without the all-tiers metric."""
        return [n for n in self._clue_tiers() if n.metric != CLUE_ALL]

    def _clue_tiers(self) -> list[MetricName]:
        return [n for n in self.names if n.metric.startswith(CLUE_PREFIX)]


def metric_index(rows: Iterable[MetricName]) -> MetricIndex:
    """The index of the rows wom.py knows, in `wom.Metric` order."""
    by_metric = {row.metric: row for row in rows}
    order = [m.value for m in Metric]
    return MetricIndex(tuple(by_metric[m] for m in order if m in by_metric))
