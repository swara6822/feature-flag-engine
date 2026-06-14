from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.segments.segment_service import SegmentService
from app.core.dependencies import get_segment_service
from app.websocket.manager import manager

router = APIRouter(prefix="/segments", tags=["Segments"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class CreateSegmentRequest(BaseModel):
    name: str
    description: str = ""


class UpdateSegmentRequest(BaseModel):
    name: str | None = None
    description: str | None = None


class AssignUserRequest(BaseModel):
    user_id: str


class SegmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    description: str
    created_at: datetime


def _serialize(segment) -> dict:
    return SegmentResponse.model_validate(segment).model_dump(mode="json")


# ---------------------------------------------------------------------------
# Routes
# NOTE: /user/{user_id} must come before /{segment_id}
# ---------------------------------------------------------------------------

@router.post("/", response_model=SegmentResponse, status_code=status.HTTP_201_CREATED)
async def create_segment(
    body: CreateSegmentRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        result = service.create(name=body.name, description=body.description)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    await manager.broadcast({"event": "CREATE", "entity_type": "segment", "data": _serialize(result)})
    return result


@router.get("/", response_model=list[SegmentResponse])
def list_segments(service: SegmentService = Depends(get_segment_service)):
    return service.list()


@router.get("/user/{user_id}", response_model=list[SegmentResponse])
def get_user_segments(user_id: str, service: SegmentService = Depends(get_segment_service)):
    return service.get_user_segments(user_id)


@router.get("/{segment_id}", response_model=SegmentResponse)
def get_segment(segment_id: str, service: SegmentService = Depends(get_segment_service)):
    try:
        return service.get_by_id(segment_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{segment_id}", response_model=SegmentResponse)
async def update_segment(
    segment_id: str,
    body: UpdateSegmentRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        result = service.update(segment_id=segment_id, name=body.name, description=body.description)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "UPDATE", "entity_type": "segment", "data": _serialize(result)})
    return result


@router.delete("/{segment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_segment(
    segment_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.delete(segment_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "DELETE", "entity_type": "segment", "data": {"id": segment_id}})


@router.post("/{segment_id}/users", status_code=status.HTTP_204_NO_CONTENT)
async def assign_user(
    segment_id: str,
    body: AssignUserRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.assign_user(segment_id=segment_id, user_id=body.user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "ASSIGN_USER", "entity_type": "segment", "data": {"segment_id": segment_id, "user_id": body.user_id}})


@router.delete("/{segment_id}/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_user(
    segment_id: str,
    user_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.remove_user(segment_id=segment_id, user_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

    await manager.broadcast({"event": "REMOVE_USER", "entity_type": "segment", "data": {"segment_id": segment_id, "user_id": user_id}})