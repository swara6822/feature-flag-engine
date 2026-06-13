from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class FeatureFlagModel(Base):
    """
    A named on/off switch with optional partial rollout and segment targeting.

    target_segments is stored as a JSON array of segment *names* so that it
    can be read without a JOIN.  The canonical list of valid segment names
    lives in the segments table; the application layer must keep them in sync.

    rollout_percentage (0-100):
      100  → flag is active for 100 % of eligible users
       10  → flag is active for a random 10 % bucket (hash-based, stable)
        0  → same as enabled=False for all users
    """

    __tablename__ = "feature_flags"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    key: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,          # lookups almost always use the key, not the PK
    )
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rollout_percentage: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=100,         # full rollout unless overridden
    )
    # e.g. ["beta_users", "internal_qa"]  — empty list means "Everyone"
    target_segments: Mapped[list[str]] = mapped_column(
        JSON,
        nullable=False,
        default=list,        # pass the built-in as a callable; avoids shared-mutable-default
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
        onupdate=lambda: datetime.now(timezone.utc),  # auto-refreshed by ORM on UPDATE
    )

    def __repr__(self) -> str:
        return (
            f"<FeatureFlag id={self.id!r} key={self.key!r} "
            f"enabled={self.enabled!r} rollout={self.rollout_percentage!r}% "
            f"segments={self.target_segments!r}>"
        )