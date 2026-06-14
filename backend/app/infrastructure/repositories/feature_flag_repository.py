from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.feature_flag import FeatureFlag
from app.domain.repositories.feature_flag_repository import (
    FeatureFlagRepository as FeatureFlagRepositoryABC,
)
from app.infrastructure.models.feature_flag_model import FeatureFlagModel


class SQLAlchemyFeatureFlagRepository(FeatureFlagRepositoryABC):
    """
    Concrete SQLAlchemy implementation of the FeatureFlag domain repository.

    Mapping contract:
      domain entity  ← _to_entity() ←  ORM model
      domain entity  → _to_model()  →  ORM model  (create only)
    """

    def __init__(self, db: Session) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_entity(model: FeatureFlagModel) -> FeatureFlag:
        return FeatureFlag(
            id=UUID(model.id),
            key=model.key,
            description=model.description,
            enabled=model.enabled,
            rollout_percentage=model.rollout_percentage,
            target_segments=list(model.target_segments or []),
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(self, feature_flag: FeatureFlag) -> FeatureFlag:
        model = FeatureFlagModel(
            id=str(feature_flag.id),
            key=feature_flag.key,
            description=feature_flag.description,
            enabled=feature_flag.enabled,
            rollout_percentage=feature_flag.rollout_percentage,
            target_segments=feature_flag.target_segments,
            created_at=feature_flag.created_at,
            updated_at=feature_flag.updated_at,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(
                f"FeatureFlag with key '{feature_flag.key}' already exists."
            )
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, feature_flag_id: str) -> FeatureFlag | None:
        model = (
            self._db.query(FeatureFlagModel)
            .filter(FeatureFlagModel.id == feature_flag_id)
            .first()
        )
        return self._to_entity(model) if model else None

    def get_by_key(self, key: str) -> FeatureFlag | None:
        model = (
            self._db.query(FeatureFlagModel)
            .filter(FeatureFlagModel.key == key)
            .first()
        )
        return self._to_entity(model) if model else None

    def list(self) -> list[FeatureFlag]:
        models = (
            self._db.query(FeatureFlagModel)
            .order_by(FeatureFlagModel.created_at.asc())
            .all()
        )
        return [self._to_entity(m) for m in models]

    def update(self, feature_flag: FeatureFlag) -> FeatureFlag:
        model = (
            self._db.query(FeatureFlagModel)
            .filter(FeatureFlagModel.id == str(feature_flag.id))
            .first()
        )
        if not model:
            raise ValueError(f"FeatureFlag '{feature_flag.id}' not found.")

        model.key = feature_flag.key
        model.description = feature_flag.description
        model.enabled = feature_flag.enabled
        model.rollout_percentage = feature_flag.rollout_percentage
        model.target_segments = feature_flag.target_segments
        # Explicit timestamp — don't rely on onupdate alone for SQLite
        model.updated_at = datetime.now(timezone.utc)

        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(
                f"FeatureFlag with key '{feature_flag.key}' already exists."
            )
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, feature_flag_id: str) -> None:
        model = (
            self._db.query(FeatureFlagModel)
            .filter(FeatureFlagModel.id == feature_flag_id)
            .first()
        )
        if not model:
            raise ValueError(f"FeatureFlag '{feature_flag_id}' not found.")
        self._db.delete(model)
        self._db.commit()