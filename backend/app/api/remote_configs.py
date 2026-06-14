from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.remote_configs.remote_config_service import RemoteConfigService
from app.core.dependencies import get_remote_config_service
from app.websocket.manager import manager

router = APIRouter(prefix="/configs", tags=["Remote Configs"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreateRemoteConfigRequest(BaseModel):
    key: str
    value: str
    value_type: str = "string"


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


def _serialize(config) -> dict:
    return RemoteConfigResponse.model_validate(config).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/", response_model=RemoteConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_config(
    body: CreateRemoteConfigRequest,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        result = service.create(key=body.key, value=body.value, value_type=body.value_type)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    await manager.broadcast({"event": "CREATE", "entity_type": "remote_config", "data": _serialize(result)})
    return result


@router.get("/", response_model=list[RemoteConfigResponse])
def list_configs(service: RemoteConfigService = Depends(get_remote_config_service)):
    return service.list()


@router.get("/key/{key}", response_model=RemoteConfigResponse)
def get_config_by_key(key: str, service: RemoteConfigService = Depends(get_remote_config_service)):
    try:
        return service.get_by_key(key)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/{config_id}", response_model=RemoteConfigResponse)
def get_config(config_id: str, service: RemoteConfigService = Depends(get_remote_config_service)):
    try:
        return service.get_by_id(config_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{config_id}", response_model=RemoteConfigResponse)
async def update_config(
    config_id: str,
    body: UpdateRemoteConfigRequest,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        result = service.update(config_id=config_id, value=body.value, value_type=body.value_type)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "UPDATE", "entity_type": "remote_config", "data": _serialize(result)})
    return result


@router.delete("/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_config(
    config_id: str,
    service: RemoteConfigService = Depends(get_remote_config_service),
):
    try:
        service.delete(config_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "DELETE", "entity_type": "remote_config", "data": {"id": config_id}})