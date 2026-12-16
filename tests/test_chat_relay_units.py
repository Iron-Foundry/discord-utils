"""The clan chat relay to Discord. No Valkey, no Discord connection."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from chat_events import relay_router
from chat_events.event_container import EventEntry
from chat_events.final_stats.post import FinalStatsError
from chat_events.models import ClanEventsConfig
from chat_events.service import ChatEventsService


def _service(channel: MagicMock) -> ChatEventsService:
    guild = MagicMock(spec=discord.Guild)
    guild.get_channel_or_thread.return_value = channel
    valkey = MagicMock()
    valkey.hget = AsyncMock(return_value=None)
    service = ChatEventsService(guild, MagicMock(), valkey, MagicMock(), "")
    service._config = ClanEventsConfig(guild_id=1, channel_id=2)
    return service


def _channel() -> MagicMock:
    channel = MagicMock(spec=discord.TextChannel)
    channel.send = AsyncMock()
    return channel


async def test_relayed_chat_pings_nobody() -> None:
    channel = _channel()
    service = _service(channel)

    data = {"player_name": "X", "raw_message": "@everyone <@123> <@&456>"}
    await service._dispatch("chat", data)
    await service.router.game_stream.close()

    kwargs = channel.send.await_args.kwargs
    text = kwargs["view"].to_components()[0]["components"][0]["content"]
    assert (
        kwargs["allowed_mentions"].to_dict() == discord.AllowedMentions.none().to_dict()
    )
    assert "@everyone" not in text


async def test_command_answer_closes_the_open_container(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    channel = _channel()
    service = _service(channel)
    answered = AsyncMock()
    monkeypatch.setattr(relay_router, "answer_chat_command", answered)

    await service._dispatch("chat", {"player_name": "X", "raw_message": "gz"})
    await service._dispatch("chat", {"player_name": "X", "raw_message": "!kc zulrah"})

    assert "view" in channel.send.await_args.kwargs
    answered.assert_awaited_once()
    assert answered.await_args is not None
    assert answered.await_args.args[0] == ("!kc", "zulrah", "X")
    assert not service.router.game_stream.is_open


@pytest.mark.parametrize("fails", [False, True])
async def test_hcim_death_posts_final_stats(
    monkeypatch: pytest.MonkeyPatch, fails: bool
) -> None:
    channel = _channel()
    service = _service(channel)
    service.router._valkey.lrange = AsyncMock(return_value=[])
    posted = AsyncMock(side_effect=FinalStatsError("down") if fails else None)
    monkeypatch.setattr(relay_router, "post_final_stats", posted)

    await service._dispatch("hcim_death", {"player_name": "Iron Ada"})

    posted.assert_awaited_once()
    assert service.router.event_stream.is_open is fails


async def test_chat_line_closes_the_event_container() -> None:
    channel = _channel()
    service = _service(channel)
    await service.router.event_stream.add(EventEntry("Pet", "received a pet"))

    await service._dispatch("chat", {"player_name": "X", "raw_message": "gz"})

    assert not service.router.event_stream.is_open
    assert service.router.game_stream.is_open
