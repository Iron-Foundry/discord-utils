"""The temp VC trigger check, against the guild the bot has at each stage.

`setup_hook` runs with a guild from `fetch_guild()`, which carries no channels.
The trigger check must wait for the live guild of `post_ready`, or it reports
the trigger and its category as missing at every start.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from temp_vc.models import TempVCConfig
from temp_vc.service import TempVCService

GUILD_ID = 1
TRIGGER_ID = 10
CATEGORY_ID = 20
NEW_TRIGGER_ID = 30


def guild(*channels: MagicMock) -> MagicMock:
    by_id = {channel.id: channel for channel in channels}
    fake = MagicMock(spec=discord.Guild)
    fake.id = GUILD_ID
    fake.get_channel.side_effect = by_id.get
    return fake


def category() -> MagicMock:
    fake = MagicMock(spec=discord.CategoryChannel)
    fake.id = CATEGORY_ID
    created = MagicMock(spec=discord.VoiceChannel)
    created.id = NEW_TRIGGER_ID
    fake.create_voice_channel = AsyncMock(return_value=created)
    return fake


def trigger() -> MagicMock:
    fake = MagicMock(spec=discord.VoiceChannel)
    fake.id = TRIGGER_ID
    return fake


def repository() -> AsyncMock:
    repo = AsyncMock()
    repo.get_config.return_value = TempVCConfig(
        guild_id=GUILD_ID,
        trigger_channel_id=TRIGGER_ID,
        trigger_channel_category_id=CATEGORY_ID,
    )
    return repo


@pytest.mark.parametrize(("trigger_exists", "created"), [(True, 0), (False, 1)])
async def test_trigger_check_uses_the_live_guild(
    trigger_exists: bool, created: int
) -> None:
    live_category = category()
    live = guild(live_category, *([trigger()] if trigger_exists else []))
    service = TempVCService(guild(), repository())

    await service.initialize()
    service.guild = live
    await service.post_ready()

    assert live_category.create_voice_channel.await_count == created
    expected = TRIGGER_ID if trigger_exists else NEW_TRIGGER_ID
    assert service.trigger_channel_id == expected
