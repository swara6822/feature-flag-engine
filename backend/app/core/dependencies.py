from typing import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.infrastructure.database.session import SessionLocal
from app.infrastructure.repositories.audit_log_repository import SQLAlchemyAuditLogRepository
from app.infrastructure.repositories.feature_flag_repository import SQLAlchemyFeatureFlagRepository
from app.infrastructure.repositories.remote_config_repository import SQLAlchemyRemoteConfigRepository
from app.infrastructure.repositories.segment_repository import SQLAlchemySegmentRepository
from app.application.use_cases.feature_flags.feature_flag_service import FeatureFlagService
from app.application.use_cases.remote_configs.remote_config_service import RemoteConfigService
from app.application.use_cases.segments.segment_service import SegmentService
from app.application.use_cases.audit_logs.audit_log_service import AuditLogService


# ---------------------------------------------------------------------------
# Database session
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Repository providers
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


# ---------------------------------------------------------------------------
# Service providers  (use these in route handlers via Depends)
# ---------------------------------------------------------------------------

def get_feature_flag_service(
    flag_repo: SQLAlchemyFeatureFlagRepository = Depends(get_feature_flag_repo),
    segment_repo: SQLAlchemySegmentRepository = Depends(get_segment_repo),
    audit_repo: SQLAlchemyAuditLogRepository = Depends(get_audit_log_repo),
) -> FeatureFlagService:
    return FeatureFlagService(flag_repo, segment_repo, audit_repo)


def get_remote_config_service(
    config_repo: SQLAlchemyRemoteConfigRepository = Depends(get_remote_config_repo),
    audit_repo: SQLAlchemyAuditLogRepository = Depends(get_audit_log_repo),
) -> RemoteConfigService:
    return RemoteConfigService(config_repo, audit_repo)


def get_segment_service(
    segment_repo: SQLAlchemySegmentRepository = Depends(get_segment_repo),
    audit_repo: SQLAlchemyAuditLogRepository = Depends(get_audit_log_repo),
) -> SegmentService:
    return SegmentService(segment_repo, audit_repo)


def get_audit_log_service(
    audit_repo: SQLAlchemyAuditLogRepository = Depends(get_audit_log_repo),
) -> AuditLogService:
    return AuditLogService(audit_repo)