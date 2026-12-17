"""A relay channel message from Discord: refused without a linked RSN, else sent on."""

from __future__ import annotations

import io
import json
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest
from PIL import Image

from chat_events.discord_emoji import sync_discord_emoji
from chat_events.discord_relay import REFUSAL, relay_member_message
from chat_events.rank_emoji_sync import png_bytes


def _message() -> MagicMock:
    message = MagicMock()
    message.content = "cox at 8?"
    message.guild.id = 9
    message.id = 1234
    message.delete = AsyncMock()
    message.author.send = AsyncMock()
    return message


def _service(info: tuple[str, str | None] | None) -> MagicMock:
    service = MagicMock()
    service.sender_info = AsyncMock(return_value=info)
    service.publish_to_game = AsyncMock()
    service.router.add_chat_line = AsyncMock()
    service.discord_emoji = "<:discord:7> "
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
                "message_id": 1234,
            },
            "<:discord:7> **Iron Ada**: cox at 8?",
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
    added = service.router.add_chat_line.await_args
    message.delete.assert_awaited_once()
    assert (json.loads(published.args[0]) if published else None) == sent
    assert (added.args[0] if added else None) == line
    assert message.author.send.await_count == (1 if info is None else 0)
    if info is None:
        assert message.author.send.await_args.args[0] == REFUSAL


def _emoji(name: str, emoji_id: int) -> MagicMock:
    emoji = MagicMock(id=emoji_id)
    emoji.name = name
    return emoji


@pytest.mark.parametrize(
    ("existing", "upload", "markup", "uploads"),
    [
        ([_emoji("discord", 3)], None, "<:discord:3> ", 0),
        ([_emoji("rank_gold", 4)], _emoji("discord", 8), "<:discord:8> ", 1),
        ([], discord.HTTPException(MagicMock(status=400), "bad"), "", 1),
    ],
    ids=["known", "uploaded", "upload-failed"],
)
async def test_discord_emoji_is_uploaded_once(
    existing: list[MagicMock], upload: object, markup: str, uploads: int
) -> None:
    bot = MagicMock()
    bot.fetch_application_emojis = AsyncMock(return_value=existing)
    bot.create_application_emoji = AsyncMock(side_effect=[upload])

    assert await sync_discord_emoji(bot) == markup
    assert bot.create_application_emoji.await_count == uploads
    if uploads:
        image = bot.create_application_emoji.await_args.kwargs["image"]
        assert image.startswith(b"\x89PNG\r\n\x1a\n")


def test_rank_icon_goes_to_discord_as_png() -> None:
    webp = io.BytesIO()
    Image.new("RGBA", (26, 26), (0, 0, 0, 0)).save(webp, "WEBP", lossless=True)

    assert png_bytes(webp.getvalue()).startswith(b"\x89PNG\r\n\x1a\n")
