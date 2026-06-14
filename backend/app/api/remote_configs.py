from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.remote_configs.remote_config_service import RemoteConfigService
from app.core.dependencies import get_remote_config_service

router = APIRouter(prefix="/configs", tags=["Remote Configs"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreateRemoteConfigRequest(BaseModel):
    key: str
    value: str
    value_type: str = "string"   # string | integer | float | boolean | json


class UpdateRemoteConfigRequest(BaseModel):
    value: str | None = None
    value_type: str | None = None


class RemoteConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    key: str
    value: str
    value_type: str
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=RemoteConfigResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new remote config entry",
)
def create_config(
    body: CreateRemoteConfigRequest,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        return service.create(key=body.key, value=body.value, value_type=body.value_type)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/", response_model=list[RemoteConfigResponse], summary="List all configs")
def list_configs(service: RemoteConfigService = Depends(get_remote_config_service)):
    return service.list()


@router.get(
    "/key/{key}",
    response_model=RemoteConfigResponse,
    summary="Get config by string key",
)
def get_config_by_key(
    key: str,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        return service.get_by_key(key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{config_id}", response_model=RemoteConfigResponse, summary="Get config by ID")
def get_config(
    config_id: str,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        return service.get_by_id(config_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{config_id}", response_model=RemoteConfigResponse, summary="Update a config")
def update_config(
    config_id: str,
    body: UpdateRemoteConfigRequest,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        return service.update(
            config_id=config_id,
            value=body.value,
            value_type=body.value_type,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/{config_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a config",
)
def delete_config(
    config_id: str,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        service.delete(config_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))