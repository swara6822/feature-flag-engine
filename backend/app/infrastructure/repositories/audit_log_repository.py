from __future__ import annotations

from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.entities.audit_log import AuditLog
from app.domain.repositories.audit_log_repository import (
    AuditLogRepository as AuditLogRepositoryABC,
)
from app.infrastructure.models.audit_log_model import AuditLogModel


class SQLAlchemyAuditLogRepository(AuditLogRepositoryABC):
    """
    Append-only repository — create_log and list_logs only.
    No update or delete methods; audit logs are immutable by design.
    """

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_entity(model: AuditLogModel) -> AuditLog:
        return AuditLog(
            id=UUID(model.id),
            action=model.action,
            entity_type=model.entity_type,
            entity_id=UUID(model.entity_id) if model.entity_id else None,
            old_value=model.old_value,
            new_value=model.new_value,
            timestamp=model.timestamp,
        )

    def create_log(self, audit_log: AuditLog) -> AuditLog:
        model = AuditLogModel(
            id=str(audit_log.id),
            action=audit_log.action,
            entity_type=audit_log.entity_type,
            entity_id=str(audit_log.entity_id) if audit_log.entity_id else None,
            old_value=audit_log.old_value,
            new_value=audit_log.new_value,
            timestamp=audit_log.timestamp,
        )
        self._db.add(model)
        self._db.commit()
        self._db.refresh(model)
        return self._to_entity(model)

    def list_logs(self) -> list[AuditLog]:
        """Returns all logs, most recent first."""
        models = (
            self._db.query(AuditLogModel)
            .order_by(AuditLogModel.timestamp.desc())
            .all()
        )
        return [self._to_entity(m) for m in models]