"""États des lieux d'entrée et de sortie (US09)."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import TypeEtatDesLieux
from app.schemas.common import Money, ORMModel


class EtatCreate(BaseModel):
    type: TypeEtatDesLieux
    date_constat: datetime
    observations: str | None = Field(default=None, max_length=4000)
    retenue_caution: Money = Decimal("0.00")


class EtatOut(ORMModel):
    id: uuid.UUID
    attribution_id: uuid.UUID
    type: TypeEtatDesLieux
    date_constat: datetime
    observations: str | None = None
    retenue_caution: Money
