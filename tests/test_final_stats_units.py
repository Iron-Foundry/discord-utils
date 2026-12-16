"""The Final Stats facts and images. No Discord connection, no network."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from chat_events.final_stats.collect import final_stats
from chat_events.final_stats.message import render_images
from chat_events.final_stats.model import boss_sprite
from chat_events.metric_names import MetricName, metric_index

SPRITES = {
    "ZULRAH": 1,
    "ARTIO_CALLISTO": 2,
    "THEATRE_OF_BLOOD": 3,
    "ROYAL_TITANS": 4,
    "Archive Guardian": 5,
}
NAMES = metric_index(
    [
        MetricName("attack", "skill", "Attack", ()),
        MetricName("zulrah", "boss", "Zulrah", ()),
        MetricName("vorkath", "boss", "Vorkath", ()),
        MetricName("clue_scrolls_easy", "activity", "Clue Scrolls (Easy)", ()),
    ]
)
PLAYER = {
    "displayName": "Iron Ada",
    "latestSnapshot": {
        "data": {
            "skills": {
                "overall": {"level": 1500, "experience": 50_000_000},
                "attack": {"level": 85, "experience": 3_300_000},
            },
            "bosses": {"zulrah": {"kills": 412}, "vorkath": {"kills": -1}},
            "activities": {"clue_scrolls_easy": {"score": 142}},
        }
    },
}


@pytest.mark.parametrize(
    ("metric", "sprite"),
    [
        ("zulrah", 1),
        ("callisto", 2),
        ("theatre_of_blood_hard_mode", 3),
        ("the_royal_titans", 4),
        ("the_fractured_archive", 5),
        ("vorkath", None),
    ],
)
def test_boss_sprite_matches_the_wom_key(metric: str, sprite: int | None) -> None:
    assert boss_sprite(metric, SPRITES) == sprite


def test_unranked_bosses_count_zero() -> None:
    stats = final_stats(PLAYER, NAMES, SPRITES, {}, {})
    counts = {k.name: k.count for k in stats.kill_counts}
    assert counts == {"Zulrah": 412, "Vorkath": 0}
    assert [(c.name, c.count) for c in stats.clues] == [("Easy", 142)]


def test_no_tasks_snapshot_leaves_out_the_image() -> None:
    stats = final_stats(PLAYER, NAMES, SPRITES, {}, {})
    images = render_images(stats, {})
    assert [name for name, _data, _alt in images] == [
        "final-levels.webp",
        "final-kc-1.webp",
        "final-clues.webp",
        "final-items.webp",
    ]
    assert Image.open(io.BytesIO(images[0][1])).format == "WEBP"
