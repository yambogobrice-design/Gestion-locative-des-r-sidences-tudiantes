"""Notifications internes : formes exposées par l'API."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import ORMModel


class NotificationOut(ORMModel):
    id: uuid.UUID
    type: str
    message: str
    entite_id: uuid.UUID | None = None
    lu: bool
    cree_le: datetime


class NotificationsLues(BaseModel):
    ids: list[uuid.UUID] | None = None
