from abc import ABC, abstractmethod

from app.domain.entities.audit_log import AuditLog


class AuditLogRepository(ABC):

    @abstractmethod
    def create_log(self, audit_log: AuditLog) -> AuditLog:
        pass

    @abstractmethod
    def list_logs(self) -> list[AuditLog]:
        pass