from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict

from app.application.use_cases.segments.segment_service import SegmentService
from app.core.dependencies import get_segment_service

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


# ---------------------------------------------------------------------------
# Routes
# NOTE: /user/{user_id} must come before /{segment_id} to avoid mis-routing.
# ---------------------------------------------------------------------------

@router.post(
    "/",
    response_model=SegmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new segment",
)
def create_segment(
    body: CreateSegmentRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        return service.create(name=body.name, description=body.description)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/", response_model=list[SegmentResponse], summary="List all segments")
def list_segments(service: SegmentService = Depends(get_segment_service)):
    return service.list()


@router.get(
    "/user/{user_id}",
    response_model=list[SegmentResponse],
    summary="Get all segments a user belongs to",
)
def get_user_segments(
    user_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    return service.get_user_segments(user_id)


@router.get("/{segment_id}", response_model=SegmentResponse, summary="Get segment by ID")
def get_segment(
    segment_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        return service.get_by_id(segment_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/{segment_id}", response_model=SegmentResponse, summary="Update a segment")
def update_segment(
    segment_id: str,
    body: UpdateSegmentRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        return service.update(
            segment_id=segment_id,
            name=body.name,
            description=body.description,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/{segment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a segment (also removes all memberships)",
)
def delete_segment(
    segment_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.delete(segment_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/{segment_id}/users",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Add a user to a segment",
)
def assign_user(
    segment_id: str,
    body: AssignUserRequest,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.assign_user(segment_id=segment_id, user_id=body.user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete(
    "/{segment_id}/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a user from a segment",
)
def remove_user(
    segment_id: str,
    user_id: str,
    service: SegmentService = Depends(get_segment_service),
):
    try:
        service.remove_user(segment_id=segment_id, user_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))