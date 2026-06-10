from abc import ABC, abstractmethod

from app.domain.entities.remote_config import RemoteConfig


class RemoteConfigRepository(ABC):

    @abstractmethod
    def create(self, remote_config: RemoteConfig) -> RemoteConfig:
        pass

    @abstractmethod
    def get_by_id(self, remote_config_id: str) -> RemoteConfig | None:
        pass

    @abstractmethod
    def get_by_key(self, key: str) -> RemoteConfig | None:
        pass

    @abstractmethod
    def list(self) -> list[RemoteConfig]:
        pass

    @abstractmethod
    def update(self, remote_config: RemoteConfig) -> RemoteConfig:
        pass

    @abstractmethod
    def delete(self, remote_config_id: str) -> None:
        pass