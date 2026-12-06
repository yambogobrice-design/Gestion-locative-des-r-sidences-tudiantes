"""Référentiels : campus et bâtiments (US01, US02, US03)."""

import uuid

from app.models.enums import GenreBatiment
from app.schemas.common import ORMModel


class CampusOut(ORMModel):
    id: uuid.UUID
    nom: str
    localisation: str


class BatimentOut(ORMModel):
    id: uuid.UUID
    campus_id: uuid.UUID
    code: str
    genre_habituel: GenreBatiment
