from __future__ import annotations

import json
from uuid import UUID

from app.domain.entities.audit_log import AuditLog
from app.domain.entities.remote_config import RemoteConfig
from app.domain.repositories.audit_log_repository import AuditLogRepository
from app.domain.repositories.remote_config_repository import RemoteConfigRepository

# Mirrors VALUE_TYPES in remote_config_model.py — kept in sync manually
VALID_VALUE_TYPES = {"string", "integer", "float", "boolean", "json"}


class RemoteConfigService:

    def __init__(
        self,
        config_repo: RemoteConfigRepository,
        audit_repo: AuditLogRepository,
    ) -> None:
        self._configs = config_repo
        self._audit = audit_repo

    def _log(self, action: str, entity_id: UUID, old: object, new: object) -> None:
        self._audit.create_log(
            AuditLog(
                action=action,
                entity_type="remote_config",
                entity_id=entity_id,
                old_value=json.dumps(old, default=str),
                new_value=json.dumps(new, default=str),
            )
        )

    def _snapshot(self, config: RemoteConfig) -> dict:
        return {
            "key": config.key,
            "value": config.value,
            "value_type": config.value_type,
        }

    def _validate_type(self, value_type: str) -> None:
        if value_type not in VALID_VALUE_TYPES:
            raise ValueError(
                f"Invalid value_type '{value_type}'. "
                f"Must be one of: {sorted(VALID_VALUE_TYPES)}"
            )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(
        self,
        key: str,
        value: str,
        value_type: str = "string",
    ) -> RemoteConfig:
        self._validate_type(value_type)
        config = RemoteConfig(key=key, value=value, value_type=value_type)
        created = self._configs.create(config)
        self._log("CREATE", created.id, {}, self._snapshot(created))
        return created

    def get_by_id(self, config_id: str) -> RemoteConfig:
        config = self._configs.get_by_id(config_id)
        if not config:
            raise ValueError(f"RemoteConfig '{config_id}' not found.")
        return config

    def get_by_key(self, key: str) -> RemoteConfig:
        config = self._configs.get_by_key(key)
        if not config:
            raise ValueError(f"RemoteConfig with key '{key}' not found.")
        return config

    def list(self) -> list[RemoteConfig]:
        return self._configs.list()

    def update(
        self,
        config_id: str,
        value: str | None = None,
        value_type: str | None = None,
    ) -> RemoteConfig:
        config = self.get_by_id(config_id)
        old = self._snapshot(config)

        if value is not None:
            config.value = value
        if value_type is not None:
            self._validate_type(value_type)
            config.value_type = value_type

        updated = self._configs.update(config)
        self._log("UPDATE", updated.id, old, self._snapshot(updated))
        return updated

    def delete(self, config_id: str) -> None:
        config = self.get_by_id(config_id)
        self._configs.delete(config_id)
        self._log("DELETE", config.id, self._snapshot(config), {})