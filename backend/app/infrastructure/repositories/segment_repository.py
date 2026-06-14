from __future__ import annotations

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.entities.segment import Segment
from app.domain.repositories.segment_repository import (
    SegmentRepository as SegmentRepositoryABC,
)
from app.infrastructure.models.segment_model import SegmentModel
from app.infrastructure.models.segment_user_model import SegmentUserModel


class SQLAlchemySegmentRepository(SegmentRepositoryABC):

    def __init__(self, db: Session) -> None:
        self._db = db

    @staticmethod
    def _to_entity(model: SegmentModel) -> Segment:
        return Segment(
            id=UUID(model.id),
            name=model.name,
            description=model.description,
            created_at=model.created_at,
        )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    def create(self, segment: Segment) -> Segment:
        model = SegmentModel(
            id=str(segment.id),
            name=segment.name,
            description=segment.description,
            created_at=segment.created_at,
        )
        self._db.add(model)
        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(f"Segment with name '{segment.name}' already exists.")
        self._db.refresh(model)
        return self._to_entity(model)

    def get_by_id(self, segment_id: str) -> Segment | None:
        model = (
            self._db.query(SegmentModel)
            .filter(SegmentModel.id == segment_id)
            .first()
        )
        return self._to_entity(model) if model else None

    def get_by_name(self, name: str) -> Segment | None:
        model = (
            self._db.query(SegmentModel)
            .filter(SegmentModel.name == name)
            .first()
        )
        return self._to_entity(model) if model else None

    def list(self) -> list[Segment]:
        models = (
            self._db.query(SegmentModel)
            .order_by(SegmentModel.created_at.asc())
            .all()
        )
        return [self._to_entity(m) for m in models]

    def update(self, segment: Segment) -> Segment:
        model = (
            self._db.query(SegmentModel)
            .filter(SegmentModel.id == str(segment.id))
            .first()
        )
        if not model:
            raise ValueError(f"Segment '{segment.id}' not found.")

        model.name = segment.name
        model.description = segment.description

        try:
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ValueError(f"Segment with name '{segment.name}' already exists.")
        self._db.refresh(model)
        return self._to_entity(model)

    def delete(self, segment_id: str) -> None:
        model = (
            self._db.query(SegmentModel)
            .filter(SegmentModel.id == segment_id)
            .first()
        )
        if not model:
            raise ValueError(f"Segment '{segment_id}' not found.")
        # cascade="all, delete-orphan" on the relationship handles
        # segment_users rows automatically
        self._db.delete(model)
        self._db.commit()

    # ------------------------------------------------------------------
    # User membership
    # ------------------------------------------------------------------

    def assign_user(self, segment_id: str, user_id: str) -> None:
        """Idempotent — silently succeeds if the user is already a member."""
        existing = (
            self._db.query(SegmentUserModel)
            .filter(
                SegmentUserModel.segment_id == segment_id,
                SegmentUserModel.user_id == user_id,
            )
            .first()
        )
        if existing:
            return
        membership = SegmentUserModel(segment_id=segment_id, user_id=user_id)
        self._db.add(membership)
        self._db.commit()

    def remove_user(self, segment_id: str, user_id: str) -> None:
        """Idempotent — silently succeeds if the user was not a member."""
        membership = (
            self._db.query(SegmentUserModel)
            .filter(
                SegmentUserModel.segment_id == segment_id,
                SegmentUserModel.user_id == user_id,
            )
            .first()
        )
        if membership:
            self._db.delete(membership)
            self._db.commit()

    def get_user_segments(self, user_id: str) -> list[Segment]:
        """Return all segments the given user belongs to."""
        models = (
            self._db.query(SegmentModel)
            .join(SegmentUserModel, SegmentModel.id == SegmentUserModel.segment_id)
            .filter(SegmentUserModel.user_id == user_id)
            .order_by(SegmentModel.created_at.asc())
            .all()
        )
        return [self._to_entity(m) for m in models]