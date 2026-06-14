from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.feature_flags.feature_flag_service import FeatureFlagService
from app.core.dependencies import get_feature_flag_service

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
# Routes
# NOTE: static-prefix routes (/key/..., /key/.../evaluate) must be declared
# BEFORE the dynamic /{flag_id} route so FastAPI matches them correctly.
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=FeatureFlagResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new feature flag",
)
def create_flag(
    body: CreateFeatureFlagRequest,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        return service.create(
            key=body.key,
            description=body.description,
            enabled=body.enabled,
            rollout_percentage=body.rollout_percentage,
            target_segments=body.target_segments,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/", response_model=list[FeatureFlagResponse], summary="List all flags")
def list_flags(service: FeatureFlagService = Depends(get_feature_flag_service)):
    return service.list()


@router.get(
    "/key/{key}/evaluate",
    response_model=EvaluateResponse,
    summary="Evaluate a flag for a specific user (rollout + segment check)",
)
def evaluate_flag(
    key: str,
    user_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    enabled = service.evaluate(key=key, user_id=user_id)
    return EvaluateResponse(key=key, user_id=user_id, enabled=enabled)


@router.get(
    "/key/{key}",
    response_model=FeatureFlagResponse,
    summary="Get flag by string key",
)
def get_flag_by_key(
    key: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        return service.get_by_key(key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{flag_id}", response_model=FeatureFlagResponse, summary="Get flag by ID")
def get_flag(
    flag_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        return service.get_by_id(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{flag_id}", response_model=FeatureFlagResponse, summary="Update a flag")
def update_flag(
    flag_id: str,
    body: UpdateFeatureFlagRequest,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        return service.update(
            flag_id=flag_id,
            key=body.key,
            description=body.description,
            enabled=body.enabled,
            rollout_percentage=body.rollout_percentage,
            target_segments=body.target_segments,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/{flag_id}/toggle",
    response_model=FeatureFlagResponse,
    summary="Flip a flag on ↔ off",
)
def toggle_flag(
    flag_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        return service.toggle(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/{flag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a flag",
)
def delete_flag(
    flag_id: str,
    service: FeatureFlagService = Depends(get_feature_flag_service),
):
    try:
        service.delete(flag_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))