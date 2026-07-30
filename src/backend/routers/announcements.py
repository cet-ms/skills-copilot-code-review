"""
Announcement endpoints for the High School Management System API

Announcements are short banner messages shown on the home page. They are stored
in the database so they can be managed at runtime by signed in teachers.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, field_validator, model_validator
from pymongo import ReturnDocument

from ..database import announcements_collection
from .auth import require_teacher

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/announcements",
    tags=["announcements"]
)

TITLE_MAX_LENGTH = 120
MESSAGE_MAX_LENGTH = 500


class AnnouncementPayload(BaseModel):
    """Fields accepted when creating or updating an announcement."""

    title: str = Field(min_length=1, max_length=TITLE_MAX_LENGTH)
    message: str = Field(min_length=1, max_length=MESSAGE_MAX_LENGTH)
    start_date: Optional[datetime] = None
    expiration_date: datetime

    @field_validator("title", "message")
    @classmethod
    def strip_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Value cannot be blank")
        return stripped

    @model_validator(mode="after")
    def check_dates(self) -> "AnnouncementPayload":
        if self.start_date and self.start_date >= self.expiration_date:
            raise ValueError("Expiration date must be after the start date")
        return self


def _to_utc(value: Optional[datetime]) -> Optional[datetime]:
    """Normalize a datetime to timezone aware UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _serialize(document: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a stored announcement into a JSON friendly dictionary."""
    return {
        "id": str(document["_id"]),
        "title": document["title"],
        "message": document["message"],
        "start_date": _to_utc(document.get("start_date")),
        "expiration_date": _to_utc(document.get("expiration_date")),
        "created_by": document.get("created_by"),
        "created_at": _to_utc(document.get("created_at")),
        "updated_at": _to_utc(document.get("updated_at")),
    }


def _parse_object_id(announcement_id: str) -> ObjectId:
    """Convert a string id to an ObjectId, or report the announcement missing."""
    try:
        return ObjectId(announcement_id)
    except (InvalidId, TypeError):
        logger.warning("Rejected malformed announcement id: %r", announcement_id)
        raise HTTPException(status_code=404, detail="Announcement not found")


@router.get("", response_model=List[Dict[str, Any]])
@router.get("/", response_model=List[Dict[str, Any]])
def get_active_announcements() -> List[Dict[str, Any]]:
    """
    Get the announcements that are currently visible to everyone.

    An announcement is visible when it has no start date or the start date has
    passed, and its expiration date is still in the future.
    """
    now = datetime.now(timezone.utc)
    query = {
        "expiration_date": {"$gt": now},
        "$or": [
            {"start_date": None},
            {"start_date": {"$lte": now}},
        ],
    }

    return [
        _serialize(document)
        for document in announcements_collection.find(query).sort("created_at", -1)
    ]


@router.get("/all", response_model=List[Dict[str, Any]])
def get_all_announcements(
    teacher_username: Optional[str] = Query(None)
) -> List[Dict[str, Any]]:
    """
    Get every announcement, including scheduled and expired ones.

    - teacher_username: username of the signed in teacher (required)
    """
    require_teacher(teacher_username)

    return [
        _serialize(document)
        for document in announcements_collection.find().sort("expiration_date", -1)
    ]


@router.post("", response_model=Dict[str, Any], status_code=201)
@router.post("/", response_model=Dict[str, Any], status_code=201)
def create_announcement(
    payload: AnnouncementPayload,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Create a new announcement - requires an authenticated teacher.

    - teacher_username: username of the signed in teacher (required)
    """
    teacher = require_teacher(teacher_username)
    now = datetime.now(timezone.utc)

    document = {
        "title": payload.title,
        "message": payload.message,
        "start_date": _to_utc(payload.start_date),
        "expiration_date": _to_utc(payload.expiration_date),
        "created_by": teacher["_id"],
        "created_at": now,
        "updated_at": now,
    }

    result = announcements_collection.insert_one(document)
    return _serialize({**document, "_id": result.inserted_id})


@router.put("/{announcement_id}", response_model=Dict[str, Any])
def update_announcement(
    announcement_id: str,
    payload: AnnouncementPayload,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, Any]:
    """
    Update an existing announcement - requires an authenticated teacher.

    - announcement_id: identifier returned by the announcement endpoints
    - teacher_username: username of the signed in teacher (required)
    """
    require_teacher(teacher_username)
    object_id = _parse_object_id(announcement_id)

    updated = announcements_collection.find_one_and_update(
        {"_id": object_id},
        {"$set": {
            "title": payload.title,
            "message": payload.message,
            "start_date": _to_utc(payload.start_date),
            "expiration_date": _to_utc(payload.expiration_date),
            "updated_at": datetime.now(timezone.utc),
        }},
        return_document = ReturnDocument.AFTER
    )

    if not updated:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return _serialize(updated)


@router.delete("/{announcement_id}", response_model=Dict[str, str])
def delete_announcement(
    announcement_id: str,
    teacher_username: Optional[str] = Query(None)
) -> Dict[str, str]:
    """
    Delete an announcement - requires an authenticated teacher.

    - announcement_id: identifier returned by the announcement endpoints
    - teacher_username: username of the signed in teacher (required)
    """
    require_teacher(teacher_username)
    object_id = _parse_object_id(announcement_id)

    result = announcements_collection.delete_one({"_id": object_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Announcement not found")

    return {"message": "Announcement deleted"}
