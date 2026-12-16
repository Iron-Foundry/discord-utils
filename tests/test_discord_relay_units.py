"""A relay channel message from Discord: refused without a linked RSN, else sent on."""

from __future__ import annotations

import io
import json
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image

from chat_events.discord_relay import REFUSAL, relay_member_message
from chat_events.rank_emoji_sync import png_bytes
from chat_events.rank_emojis import rank_emojis


def _message() -> MagicMock:
    message = MagicMock()
    message.content = "cox at 8?"
    message.guild.id = 9
    message.delete = AsyncMock()
    message.author.send = AsyncMock()
    return message


def _service(info: tuple[str, str | None] | None) -> MagicMock:
    service = MagicMock()
    service.sender_info = AsyncMock(return_value=info)
    service.publish_to_game = AsyncMock()
    service.discord_stream.add = AsyncMock()
    service.rank_emojis = rank_emojis([("rank_sapphire", 5)])
    return service


@pytest.mark.parametrize(
    ("info", "sent", "line"),
    [
        (None, None, None),
        (
            ("Iron Ada", "sapphire"),
            {
                "sender": "Iron Ada",
                "rank": "sapphire",
                "message": "cox at 8?",
                "guild_id": 9,
            },
            "<:rank_sapphire:5> **Iron Ada**: cox at 8?",
        ),
    ],
    ids=["unlinked-refused", "linked-sent"],
)
async def test_message_is_removed_then_refused_or_sent(
    info: tuple[str, str | None] | None,
    sent: dict[str, object] | None,
    line: str | None,
) -> None:
    message, service = _message(), _service(info)

    await relay_member_message(service, message)

    published = service.publish_to_game.await_args
    added = service.discord_stream.add.await_args
    message.delete.assert_awaited_once()
    assert (json.loads(published.args[0]) if published else None) == sent
    assert (added.args[0] if added else None) == line
    assert message.author.send.await_count == (1 if info is None else 0)
    if info is None:
        assert message.author.send.await_args.args[0] == REFUSAL


def test_rank_icon_goes_to_discord_as_png() -> None:
    webp = io.BytesIO()
    Image.new("RGBA", (26, 26), (0, 0, 0, 0)).save(webp, "WEBP", lossless=True)

    assert png_bytes(webp.getvalue()).startswith(b"\x89PNG\r\n\x1a\n")
