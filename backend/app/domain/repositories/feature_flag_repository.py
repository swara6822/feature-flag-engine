from abc import ABC, abstractmethod

from app.domain.entities.feature_flag import FeatureFlag


class FeatureFlagRepository(ABC):

    @abstractmethod
    def create(self, feature_flag: FeatureFlag) -> FeatureFlag:
        pass

    @abstractmethod
    def get_by_id(self, feature_flag_id: str) -> FeatureFlag | None:
        pass

    @abstractmethod
    def get_by_key(self, key: str) -> FeatureFlag | None:
        pass

    @abstractmethod
    def list(self) -> list[FeatureFlag]:
        pass

    @abstractmethod
    def update(self, feature_flag: FeatureFlag) -> FeatureFlag:
        pass

    @abstractmethod
    def delete(self, feature_flag_id: str) -> None:
        pass
    