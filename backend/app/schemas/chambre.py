"""Chambres : création et liste (US01, US03)."""

import uuid

from pydantic import BaseModel, Field

from app.models.enums import StatutChambre, TypeChambre
from app.schemas.common import Money, ORMModel


class ChambreCreate(BaseModel):
    batiment_id: uuid.UUID
    numero: str = Field(min_length=1, max_length=10, pattern=r"^[A-Za-z0-9\-/]+$")
    type_chambre: TypeChambre
    capacite: int = Field(ge=1, le=2)
    loyer_mensuel: Money


class ChambreOut(ORMModel):
    id: uuid.UUID
    batiment_id: uuid.UUID
    numero: str
    type_chambre: TypeChambre
    capacite: int
    places_disponibles: int
    loyer_mensuel: Money
    statut: StatutChambre
    en_maintenance: bool = False
    occupants: list[uuid.UUID] = []
    batiment_code: str


class ChambreMaintenanceUpdate(BaseModel):
    en_maintenance: bool
