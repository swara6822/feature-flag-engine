from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    # Imported only for type-checker; avoids a circular import at runtime
    # because SegmentUserModel already imports nothing from here.
    from app.infrastructure.models.segment_user_model import SegmentUserModel


class SegmentModel(Base):
    """
    A named cohort of users (e.g. "beta_users", "internal_qa").

    Members are tracked via the segment_users join table.
    The cascade="all, delete-orphan" ensures all SegmentUser rows are
    removed automatically when a Segment is deleted.

    Note: Segments do NOT have an updated_at column because updating a
    segment's metadata is rare and the domain entity does not define one.
    If you later need change tracking, add it here and in the entity.
    """

    __tablename__ = "segments"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    # One segment → many segment_user rows
    users: Mapped[list[SegmentUserModel]] = relationship(
        "SegmentUserModel",
        back_populates="segment",
        cascade="all, delete-orphan",
        lazy="select",       # load on access; use "joined" if N+1 becomes a problem
    )

    def __repr__(self) -> str:
        return f"<Segment id={self.id!r} name={self.name!r}>"