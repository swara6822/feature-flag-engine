from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.entities.segment import Segment


class SegmentRepository(ABC):

    @abstractmethod
    def create(self, segment: Segment) -> Segment:
        pass

    @abstractmethod
    def get_by_id(self, segment_id: str) -> Segment | None:
        pass

    @abstractmethod
    def get_by_name(self, name: str) -> Segment | None:
        pass

    @abstractmethod
    def list(self) -> list[Segment]:
        pass

    @abstractmethod
    def update(self, segment: Segment) -> Segment:
        pass

    @abstractmethod
    def delete(self, segment_id: str) -> None:
        pass

    @abstractmethod
    def assign_user(self, segment_id: str, user_id: str) -> None:
        pass

    @abstractmethod
    def remove_user(self, segment_id: str, user_id: str) -> None:
        pass

    @abstractmethod
    def get_user_segments(self, user_id: str) -> list[Segment]:
        pass
    