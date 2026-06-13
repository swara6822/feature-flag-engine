from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class AuditLogModel(Base):
    """
    Append-only record of every mutation in the system.
    Never updated or deleted — only inserted.

    entity_id is nullable because some actions (e.g. bulk-clear) may not
    target a single entity.
    """

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )
    # e.g. "TOGGLE_FLAG", "UPDATE_CONFIG", "CREATE_SEGMENT"
    action: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    # e.g. "feature_flag", "remote_config", "segment"
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    # UUID of the affected row; None for system-level actions
    entity_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    # Serialised snapshot before the change (JSON string or plain value)
    old_value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Serialised snapshot after the change
    new_value: Mapped[str] = mapped_column(Text, nullable=False, default="")
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,          # common to query "latest N logs"
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog id={self.id!r} action={self.action!r} "
            f"entity_type={self.entity_type!r} entity_id={self.entity_id!r} "
            f"timestamp={self.timestamp!r}>"
        )