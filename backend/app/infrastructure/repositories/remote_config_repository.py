from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.remote_config import RemoteConfig
from app.domain.repositories.remote_config_repository import (
    RemoteConfigRepository as RemoteConfigRepositoryABC,
)
from app.infrastructure.models.remote_config_model import RemoteConfigModel


class SQLAlchemyRemoteConfigRepository(RemoteConfigRepositoryABC):

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_entity(model: RemoteConfigModel) -> RemoteConfig:
        return RemoteConfig(
            id=UUID(model.id),
            key=model.key,
            value=model.value,
            value_type=model.value_type,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    def create(self, remote_config: RemoteConfig) -> RemoteConfig:
        model = RemoteConfigModel(
            id=str(remote_config.id),
            key=remote_config.key,
            value=remote_config.value,
            value_type=remote_config.value_type,
            created_at=remote_config.created_at,
            updated_at=remote_config.updated_at,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(
                f"RemoteConfig with key '{remote_config.key}' already exists."
            )
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, remote_config_id: str) -> RemoteConfig | None:
        model = (
            self._db.query(RemoteConfigModel)
            .filter(RemoteConfigModel.id == remote_config_id)
            .first()
        )
        return self._to_entity(model) if model else None

    def get_by_key(self, key: str) -> RemoteConfig | None:
        model = (
            self._db.query(RemoteConfigModel)
            .filter(RemoteConfigModel.key == key)
            .first()
        )
        return self._to_entity(model) if model else None

    def list(self) -> list[RemoteConfig]:
        models = (
            self._db.query(RemoteConfigModel)
            .order_by(RemoteConfigModel.created_at.asc())
            .all()
        )
        return [self._to_entity(m) for m in models]

    def update(self, remote_config: RemoteConfig) -> RemoteConfig:
        model = (
            self._db.query(RemoteConfigModel)
            .filter(RemoteConfigModel.id == str(remote_config.id))
            .first()
        )
        if not model:
            raise ValueError(f"RemoteConfig '{remote_config.id}' not found.")

        model.key = remote_config.key
        model.value = remote_config.value
        model.value_type = remote_config.value_type
        model.updated_at = datetime.now(timezone.utc)

        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(
                f"RemoteConfig with key '{remote_config.key}' already exists."
            )
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, remote_config_id: str) -> None:
        model = (
            self._db.query(RemoteConfigModel)
            .filter(RemoteConfigModel.id == remote_config_id)
            .first()
        )
        if not model:
            raise ValueError(f"RemoteConfig '{remote_config_id}' not found.")
        self._db.delete(model)
        self._db.commit()