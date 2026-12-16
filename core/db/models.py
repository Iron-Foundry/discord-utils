"""SQLAlchemy ORM models for discord-utils.

Mirrors the tables created by the ensure_tables() DDL helper.
Must stay in sync with the schema defined in core/db/engine.py.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, Boolean, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TIMESTAMP


class Base(DeclarativeBase):
    pass


class TempVCConfig(Base):
    __tablename__ = "temp_vc_config"

    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    trigger_channel_id: Mapped[int | None] = mapped_column(BigInteger)
    trigger_channel_category_id: Mapped[int | None] = mapped_column(BigInteger)
    active_channels: Mapped[dict[str, int]] = mapped_column(
        JSONB, nullable=False, server_default="{}"
    )


class TempVCUserSettings(Base):
    __tablename__ = "temp_vc_user_settings"

    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    private: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    whitelist: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, server_default="[]"
    )


class ClanEventsConfig(Base):
    __tablename__ = "clan_events_config"

    guild_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    channel_id: Mapped[int | None] = mapped_column(BigInteger)


class Event(Base):
    """Shared events table (owned by api-backend, written to by discord-utils for testing)."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), nullable=False
    )
    player_name: Mapped[str | None] = mapped_column(Text)
    sender: Mapped[str | None] = mapped_column(Text)
    is_league_world: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false"
    )
    raw_message: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, server_default="{}"
    )
    user_id: Mapped[int | None] = mapped_column(BigInteger)


class User(Base):
    """Read-only view of the shared users table (owned by api-backend)."""

    __tablename__ = "users"

    discord_user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    rsn: Mapped[str | None] = mapped_column(Text)
    clan_rank: Mapped[str | None] = mapped_column(Text)


class WomMetricName(Base):
    """Read-only view of the shared wom_metric_names table (owned by api-backend)."""

    __tablename__ = "wom_metric_names"

    metric: Mapped[str] = mapped_column(Text, primary_key=True)
    kind: Mapped[str] = mapped_column(Text)
    display_name: Mapped[str] = mapped_column(Text)
    aliases: Mapped[list[str]] = mapped_column(ARRAY(Text))
