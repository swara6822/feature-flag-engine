from __future__ import annotations

import hashlib
import json
from uuid import UUID

from app.domain.entities.audit_log import AuditLog
from app.domain.entities.feature_flag import FeatureFlag
from app.domain.repositories.audit_log_repository import AuditLogRepository
from app.domain.repositories.feature_flag_repository import FeatureFlagRepository
from app.domain.repositories.segment_repository import SegmentRepository


class FeatureFlagService:
    """
    All feature-flag use cases in one place.

    Injected via ABC interfaces — no SQLAlchemy imports here.
    The concrete implementations are wired in dependencies.py.
    """

    def __init__(
        self,
        flag_repo: FeatureFlagRepository,
        segment_repo: SegmentRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self._flags = flag_repo
        self._segments = segment_repo
        self._audit = audit_repo

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _log(self, action: str, entity_id: UUID, old: object, new: object) -> None:
        self._audit.create_log(
            AuditLog(
                action=action,
                entity_type="feature_flag",
                entity_id=entity_id,
                old_value=json.dumps(old, default=str),
                new_value=json.dumps(new, default=str),
            )
        )

    def _snapshot(self, flag: FeatureFlag) -> dict:
        return {
            "key": flag.key,
            "enabled": flag.enabled,
            "rollout_percentage": flag.rollout_percentage,
            "target_segments": flag.target_segments,
        }

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(
        self,
        key: str,
        description: str = "",
        enabled: bool = False,
        rollout_percentage: int = 100,
        target_segments: list[str] | None = None,
    ) -> FeatureFlag:
        flag = FeatureFlag(
            key=key,
            description=description,
            enabled=enabled,
            rollout_percentage=rollout_percentage,
            target_segments=target_segments or [],
        )
        created = self._flags.create(flag)
        self._log("CREATE", created.id, {}, self._snapshot(created))
        return created

    def get_by_id(self, flag_id: str) -> FeatureFlag:
        flag = self._flags.get_by_id(flag_id)
        if not flag:
            raise ValueError(f"FeatureFlag '{flag_id}' not found.")
        return flag

    def get_by_key(self, key: str) -> FeatureFlag:
        flag = self._flags.get_by_key(key)
        if not flag:
            raise ValueError(f"FeatureFlag with key '{key}' not found.")
        return flag

    def list(self) -> list[FeatureFlag]:
        return self._flags.list()

    def update(
        self,
        flag_id: str,
        key: str | None = None,
        description: str | None = None,
        enabled: bool | None = None,
        rollout_percentage: int | None = None,
        target_segments: list[str] | None = None,
    ) -> FeatureFlag:
        flag = self.get_by_id(flag_id)
        old = self._snapshot(flag)

        if key is not None:
            flag.key = key
        if description is not None:
            flag.description = description
        if enabled is not None:
            flag.enabled = enabled
        if rollout_percentage is not None:
            flag.rollout_percentage = rollout_percentage
        if target_segments is not None:
            flag.target_segments = target_segments

        updated = self._flags.update(flag)
        self._log("UPDATE", updated.id, old, self._snapshot(updated))
        return updated

    def delete(self, flag_id: str) -> None:
        flag = self.get_by_id(flag_id)
        self._flags.delete(flag_id)
        self._log("DELETE", flag.id, self._snapshot(flag), {})

    # ------------------------------------------------------------------
    # Toggle — the key TUI operation ([Space] to flip a flag)
    # ------------------------------------------------------------------

    def toggle(self, flag_id: str) -> FeatureFlag:
        """Atomically flip enabled → not enabled and write an audit log."""
        flag = self.get_by_id(flag_id)
        old_state = flag.enabled
        flag.enabled = not flag.enabled
        updated = self._flags.update(flag)
        self._log(
            "TOGGLE",
            updated.id,
            {"enabled": old_state},
            {"enabled": updated.enabled},
        )
        return updated

    # ------------------------------------------------------------------
    # Evaluate — is this flag ON for a specific user?
    # ------------------------------------------------------------------

    def evaluate(self, key: str, user_id: str) -> bool:
        """
        Core evaluation logic — returns True if the flag is active for user.

        Order of checks:
        1. Flag must exist and be globally enabled.
        2. If target_segments is non-empty, user must belong to at least one.
        3. If rollout_percentage < 100, user must land in the right bucket.
           Bucket = MD5(key:user_id) % 100  — stable and consistent per user.
        """
        flag = self._flags.get_by_key(key)
        if not flag or not flag.enabled:
            return False

        # Segment gate
        if flag.target_segments:
            user_segments = self._segments.get_user_segments(user_id)
            user_segment_names = {s.name for s in user_segments}
            if not any(seg in user_segment_names for seg in flag.target_segments):
                return False

        # Percentage rollout gate
        if flag.rollout_percentage < 100:
            digest = hashlib.md5(f"{key}:{user_id}".encode()).hexdigest()
            bucket = int(digest, 16) % 100
            if bucket >= flag.rollout_percentage:
                return False

        return True