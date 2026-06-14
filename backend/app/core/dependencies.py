from fastapi import Depends
from sqlalchemy.orm import Session

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.repositories.audit_log_repository import SQLAlchemyAuditLogRepository
from app.infrastructure.repositories.feature_flag_repository import SQLAlchemyFeatureFlagRepository
from app.infrastructure.repositories.remote_config_repository import SQLAlchemyRemoteConfigRepository
from app.infrastructure.repositories.segment_repository import SQLAlchemySegmentRepository


# ---------------------------------------------------------------------------
# Database session
# ---------------------------------------------------------------------------

def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Repository providers
# One function per repository — FastAPI resolves get_db automatically.
# Usage in a route:  repo: SQLAlchemyFeatureFlagRepository = Depends(get_feature_flag_repo)
# ---------------------------------------------------------------------------

def get_feature_flag_repo(
    db: Session = Depends(get_db),
) -> SQLAlchemyFeatureFlagRepository:
    return SQLAlchemyFeatureFlagRepository(db)


def get_remote_config_repo(
    db: Session = Depends(get_db),
) -> SQLAlchemyRemoteConfigRepository:
    return SQLAlchemyRemoteConfigRepository(db)


def get_segment_repo(
    db: Session = Depends(get_db),
) -> SQLAlchemySegmentRepository:
    return SQLAlchemySegmentRepository(db)


def get_audit_log_repo(
    db: Session = Depends(get_db),
) -> SQLAlchemyAuditLogRepository:
    return SQLAlchemyAuditLogRepository(db)