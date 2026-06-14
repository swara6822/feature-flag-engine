from __future__ import annotations

from app.domain.entities.audit_log import AuditLog
from app.domain.repositories.audit_log_repository import AuditLogRepository


class AuditLogService:
    """
    Read-only use cases for audit logs.
    Writing is done internally by the other services — never via this class.
    """

    def __init__(self, audit_repo: AuditLogRepository) -> None:
        self._audit = audit_repo

    def list(self) -> list[AuditLog]:
        """Returns all audit logs, most recent first."""
        return self._audit.list_logs()