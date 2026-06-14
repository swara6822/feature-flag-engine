from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.application.use_cases.audit_logs.audit_log_service import AuditLogService
from app.core.dependencies import get_audit_log_service

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class AuditLogResponse(BaseModel):
    id: UUID
    action: str
    entity_type: str
    entity_id: UUID | None
    old_value: str
    new_value: str
    timestamp: datetime


# ---------------------------------------------------------------------------
# Routes  (read-only — logs are written internally by other services)
# ---------------------------------------------------------------------------

@router.get(
    "/",
    response_model=list[AuditLogResponse],
    summary="List all audit logs, most recent first",
)
def list_logs(service: AuditLogService = Depends(get_audit_log_service)):
    return service.list()