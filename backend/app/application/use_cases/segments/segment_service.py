from __future__ import annotations

import json
from uuid import UUID

from app.domain.entities.audit_log import AuditLog
from app.domain.entities.segment import Segment
from app.domain.repositories.audit_log_repository import AuditLogRepository
from app.domain.repositories.segment_repository import SegmentRepository


class SegmentService:

    def __init__(
        self,
        segment_repo: SegmentRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self._segments = segment_repo
        self._audit = audit_repo

    def _log(self, action: str, entity_id: UUID, old: object, new: object) -> None:
        self._audit.create_log(
            AuditLog(
                action=action,
                entity_type="segment",
                entity_id=entity_id,
                old_value=json.dumps(old, default=str),
                new_value=json.dumps(new, default=str),
            )
        )

    def _snapshot(self, segment: Segment) -> dict:
        return {"name": segment.name, "description": segment.description}

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(self, name: str, description: str = "") -> Segment:
        segment = Segment(name=name, description=description)
        created = self._segments.create(segment)
        self._log("CREATE", created.id, {}, self._snapshot(created))
        return created

    def get_by_id(self, segment_id: str) -> Segment:
        segment = self._segments.get_by_id(segment_id)
        if not segment:
            raise ValueError(f"Segment '{segment_id}' not found.")
        return segment

    def get_by_name(self, name: str) -> Segment:
        segment = self._segments.get_by_name(name)
        if not segment:
            raise ValueError(f"Segment with name '{name}' not found.")
        return segment

    def list(self) -> list[Segment]:
        return self._segments.list()

    def update(
        self,
        segment_id: str,
        name: str | None = None,
        description: str | None = None,
    ) -> Segment:
        segment = self.get_by_id(segment_id)
        old = self._snapshot(segment)

        if name is not None:
            segment.name = name
        if description is not None:
            segment.description = description

        updated = self._segments.update(segment)
        self._log("UPDATE", updated.id, old, self._snapshot(updated))
        return updated

    def delete(self, segment_id: str) -> None:
        segment = self.get_by_id(segment_id)
        self._segments.delete(segment_id)
        self._log("DELETE", segment.id, self._snapshot(segment), {})

    # ------------------------------------------------------------------
    # User membership
    # ------------------------------------------------------------------

    def assign_user(self, segment_id: str, user_id: str) -> None:
        """Add user to a segment. Idempotent — safe to call multiple times."""
        self._segments.assign_user(segment_id, user_id)
        self._log(
            "ASSIGN_USER",
            UUID(segment_id),
            {},
            {"user_id": user_id},
        )

    def remove_user(self, segment_id: str, user_id: str) -> None:
        """Remove user from a segment. Idempotent — safe to call multiple times."""
        self._segments.remove_user(segment_id, user_id)
        self._log(
            "REMOVE_USER",
            UUID(segment_id),
            {"user_id": user_id},
            {},
        )

    def get_user_segments(self, user_id: str) -> list[Segment]:
        return self._segments.get_user_segments(user_id)