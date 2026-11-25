"""Read clan events from the Valkey stream, skip duplicates, and acknowledge each one.

The api-backend `app/services/dispatcher.py` writes the stream.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable
from typing import Any

from loguru import logger
from valkey.asyncio import Valkey
from valkey.exceptions import TimeoutError as ValkeyTimeoutError

STREAM_KEY = "foundry:clan_events"
CONSUMER_GROUP = "discord-utils"
CONSUMER_NAME = "discord-utils-1"
BLOCK_MS = 5000
DEDUP_TTL_SECONDS = 30
DEDUP_KEY_PREFIX = "foundry:dedup:"

Dispatch = Callable[[str, dict[str, Any]], Awaitable[None]]


class ClanEventStream:
    """Feed each clan event in the stream to one dispatch function."""

    def __init__(self, valkey: Valkey, dispatch: Dispatch) -> None:
        self._valkey = valkey
        self._dispatch = dispatch

    async def ensure_group(self) -> None:
        """Create the consumer group when it does not exist."""
        try:
            await self._valkey.xgroup_create(
                STREAM_KEY, CONSUMER_GROUP, id="0", mkstream=True
            )
            logger.info(
                "ChatEventsService: consumer group '{}' created", CONSUMER_GROUP
            )
        except Exception as exc:
            if "BUSYGROUP" in str(exc):
                logger.debug(
                    "ChatEventsService: consumer group '{}' already exists",
                    CONSUMER_GROUP,
                )
            else:
                logger.error(
                    "ChatEventsService: failed to create consumer group: {}", exc
                )

    async def consume(self) -> None:
        """Read the stream until cancelled and dispatch each event."""
        logger.info("ChatEventsService: consumer loop running")
        while True:
            try:
                results = await self._valkey.xreadgroup(
                    groupname=CONSUMER_GROUP,
                    consumername=CONSUMER_NAME,
                    streams={STREAM_KEY: ">"},
                    count=10,
                    block=BLOCK_MS,
                )
                if not results:
                    continue
                for _stream, messages in results:
                    for msg_id, fields in messages:
                        await self._dispatch_once(msg_id, fields)
            except asyncio.CancelledError:
                logger.info("ChatEventsService: consumer task cancelled")
                return
            except TimeoutError, ValkeyTimeoutError:
                continue
            except Exception as exc:
                logger.error("ChatEventsService: consumer error: {}", exc)
                await asyncio.sleep(2)

    async def _is_duplicate(self, event_type: str, data: dict[str, Any]) -> bool:
        dedup_data = {k: v for k, v in data.items() if k != "userkey"}
        raw = f"{event_type}:{json.dumps(dedup_data, sort_keys=True)}"
        fingerprint = hashlib.sha256(raw.encode()).hexdigest()
        key = f"{DEDUP_KEY_PREFIX}{fingerprint}"
        result = await self._valkey.set(key, "1", nx=True, ex=DEDUP_TTL_SECONDS)
        return result is None

    async def _dispatch_once(self, msg_id: bytes, fields: dict[bytes, bytes]) -> None:
        try:
            event_type = fields[b"type"].decode()
            data: dict[str, Any] = json.loads(fields[b"data"])
            if await self._is_duplicate(event_type, data):
                logger.debug(
                    "ChatEventsService: duplicate event '{}', skipping", event_type
                )
            else:
                await self._dispatch(event_type, data)
        except Exception as exc:
            logger.error(
                "ChatEventsService: failed to dispatch msg {}: {}", msg_id, exc
            )
        finally:
            await self._valkey.xack(STREAM_KEY, CONSUMER_GROUP, msg_id)
