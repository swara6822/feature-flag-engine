from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.feature_flags.feature_flag_service import FeatureFlagService
from app.core.dependencies import get_feature_flag_service
from app.websocket.manager import manager

router = APIRouter(prefix="/flags", tags=["Feature Flags"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreateFeatureFlagRequest(BaseModel):
    key: str
    description: str = ""
    enabled: bool = False
    rollout_percentage: int = 100
    target_segments: list[str] = []


class UpdateFeatureFlagRequest(BaseModel):
    key: str | None = None
    description: str | None = None
    enabled: bool | None = None
    rollout_percentage: int | None = None
    target_segments: list[str] | None = None


class FeatureFlagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    key: str
    description: str
    enabled: bool
    rollout_percentage: int
    target_segments: list[str]
    created_at: datetime
    updated_at: datetime


class EvaluateResponse(BaseModel):
    key: str
    user_id: str
    enabled: bool


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _serialize(flag) -> dict:
    """Convert a FeatureFlag entity to a JSON-safe dict for broadcast."""
    return FeatureFlagResponse.model_validate(flag).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Routes
# NOTE: static-prefix routes must be declared BEFORE /{flag_id}.
# ---------------------------------------------------------------------------

@router.post("/", response_model=FeatureFlagResponse, status_code=status.HTTP_201_CREATED)
async def create_flag(
    body: CreateFeatureFlagRequest,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        result = service.create(
            key=body.key,
            description=body.description,
            enabled=body.enabled,
            rollout_percentage=body.rollout_percentage,
            target_segments=body.target_segments,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    await manager.broadcast({"event": "CREATE", "entity_type": "feature_flag", "data": _serialize(result)})
    return result


@router.get("/", response_model=list[FeatureFlagResponse])
def list_flags(service: FeatureFlagService = Depends(get_feature_flag_service)):
    return service.list()


@router.get("/key/{key}/evaluate", response_model=EvaluateResponse)
def evaluate_flag(
    key: str,
    user_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    enabled = service.evaluate(key=key, user_id=user_id)
    return EvaluateResponse(key=key, user_id=user_id, enabled=enabled)


@router.get("/key/{key}", response_model=FeatureFlagResponse)
def get_flag_by_key(key: str, service: FeatureFlagService = Depends(get_feature_flag_service)):
    try:
        return service.get_by_key(key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{flag_id}", response_model=FeatureFlagResponse)
def get_flag(flag_id: str, service: FeatureFlagService = Depends(get_feature_flag_service)):
    try:
        return service.get_by_id(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{flag_id}", response_model=FeatureFlagResponse)
async def update_flag(
    flag_id: str,
    body: UpdateFeatureFlagRequest,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        result = service.update(
            flag_id=flag_id,
            key=body.key,
            description=body.description,
            enabled=body.enabled,
            rollout_percentage=body.rollout_percentage,
            target_segments=body.target_segments,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "UPDATE", "entity_type": "feature_flag", "data": _serialize(result)})
    return result


@router.post("/{flag_id}/toggle", response_model=FeatureFlagResponse)
async def toggle_flag(
    flag_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        result = service.toggle(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "TOGGLE", "entity_type": "feature_flag", "data": _serialize(result)})
    return result


@router.delete("/{flag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_flag(
    flag_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        service.delete(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "DELETE", "entity_type": "feature_flag", "data": {"id": flag_id}})