from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import UUID, uuid4


@dataclass
class AuditLog:
    id: UUID = field(default_factory=uuid4)
    action: str = ""
    entity_type: str = ""
    entity_id: UUID | None = None
    old_value: str = ""
    new_value: str = ""
    timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )