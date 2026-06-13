from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base

if TYPE_CHECKING:
    from app.infrastructure.models.segment_model import SegmentModel


class SegmentUserModel(Base):
    """
    Junction table: maps arbitrary user identifiers to segments.

    user_id is a plain string so that this layer remains agnostic about
    the authentication system.  The caller supplies whatever ID the app
    uses (UUID, email, username, etc.).

    Composite primary key (segment_id, user_id) guarantees uniqueness
    without an extra UNIQUE index.

    ForeignKey ondelete="CASCADE" keeps the DB consistent even when rows
    are removed by raw SQL outside the ORM (e.g. during migrations or tests).
    """

    __tablename__ = "segment_users"

    segment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("segments.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # No FK constraint on user_id — users are managed by the auth system,
    # not by this service.
    user_id: Mapped[str] = mapped_column(String(255), primary_key=True)

    # Many-to-one back to the parent segment
    segment: Mapped[SegmentModel] = relationship(
        "SegmentModel",
        back_populates="users",
    )

    def __repr__(self) -> str:
        return (
            f"<SegmentUser segment_id={self.segment_id!r} "
            f"user_id={self.user_id!r}>"
        )