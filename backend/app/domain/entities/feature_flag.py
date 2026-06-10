from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass
class FeatureFlag:
    id: UUID = field(default_factory=uuid4)
    key: str = ""
    description: str = ""
    enabled: bool = False
    rollout_percentage: int = 100
    target_segments: list[str] = field(default_factory=list)
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )