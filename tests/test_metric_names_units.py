from __future__ import annotations

from typing import Any

import pytest

from chat_events.metric_names import MetricName, metric_index
from chat_events.wom_embeds import clue_embed, kc_embed, level_embed

ROWS = [
    MetricName("zulrah", "boss", "Zulrah", ("zulrah", "zul")),
    MetricName("runecrafting", "skill", "Runecrafting", ("runecrafting", "rc")),
    MetricName("overall", "skill", "Overall", ("overall", "total", "all")),
    MetricName("clue_scrolls_all", "activity", "Clue Scrolls (All)", ("all",)),
    MetricName("clue_scrolls_easy", "activity", "Clue Scrolls (Easy)", ("easy",)),
    MetricName("clue_scrolls_hard", "activity", "Clue Scrolls (Hard)", ("hard",)),
    MetricName("guardians_of_the_rift", "activity", "Guardians of the Rift", ("gotr",)),
    MetricName("not_in_wom_py", "boss", "Gone Boss", ("gone",)),
]
NAMES = metric_index(ROWS)


@pytest.mark.parametrize(
    ("lookup", "query", "metric"),
    [
        ("boss", "ZUL", "zulrah"),
        ("boss", "gotr", "guardians_of_the_rift"),
        ("boss", "easy", None),
        ("boss", "gone", None),
        ("skill", "rc", "runecrafting"),
        ("skill", "all", "overall"),
        ("clue_tier", "all", "clue_scrolls_all"),
        ("clue_tier", "rc", None),
    ],
)
def test_lookup_searches_only_its_kind(
    lookup: str, query: str, metric: str | None
) -> None:
    found = getattr(NAMES, lookup)(query)

    assert (found.metric if found else None) == metric


def test_single_tiers_follow_wom_order() -> None:
    assert [n.metric for n in NAMES.single_clue_tiers()] == [
        "clue_scrolls_easy",
        "clue_scrolls_hard",
    ]


def _player(section: str, key: str, entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "displayName": "Iron Ada",
        "latestSnapshot": {"data": {section: {key: entry}}},
    }


def test_kc_embed_reads_the_activity_score() -> None:
    player = _player("activities", "guardians_of_the_rift", {"score": 96, "rank": 5})

    embed = kc_embed("Iron Ada", "gotr", player, NAMES)

    assert (embed.author.name, embed.fields[0].value) == (
        "Guardians of the Rift KC - Iron Ada",
        "96",
    )


def test_level_and_clue_embeds_use_wom_names() -> None:
    skill = _player("skills", "runecrafting", {"level": 77, "experience": 1, "rank": 9})
    clues = _player("activities", "clue_scrolls_easy", {"score": 12, "rank": 3})

    level = level_embed("Iron Ada", "rc", skill, NAMES)
    clue = clue_embed("Iron Ada", "easy", clues, NAMES)

    assert (level.author.name, clue.author.name) == (
        "Runecrafting - Iron Ada",
        "Clue Scrolls (Easy) - Iron Ada",
    )
