from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


# Allowed value_type discriminators.
# The application layer uses these to coerce the stored string on read.
VALUE_TYPES = {"string", "integer", "float", "boolean", "json"}


class RemoteConfigModel(Base):
    """
    A typed key/value pair whose value can be changed at runtime without
    redeploying the application.

    All values are stored as Text (strings) regardless of their logical type.
    value_type tells the client SDK (and the repository layer) how to
    deserialise the raw string:
        "string"  → str        e.g. "Hello, World!"
        "integer" → int        e.g. "5"
        "float"   → float      e.g. "0.95"
        "boolean" → bool       e.g. "true" / "false"
        "json"    → dict/list  e.g. '{"theme": "dark"}'
    """

    __tablename__ = "remote_configs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    key: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    # Raw serialised value; always a string on disk
    value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    value_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="string",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return (
            f"<RemoteConfig id={self.id!r} key={self.key!r} "
            f"value_type={self.value_type!r} value={self.value!r}>"
        )