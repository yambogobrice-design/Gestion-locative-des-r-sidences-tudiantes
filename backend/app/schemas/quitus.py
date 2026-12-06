"""Quitus de fin d'occupation (US06)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import Money, ORMModel


class QuitusCreate(BaseModel):
    attribution_id: uuid.UUID


class QuitusOut(ORMModel):
    id: uuid.UUID
    attribution_id: uuid.UUID
    numero_quitus: str
    date_emission: datetime
    montant_restitue: Money
    montant_retenu: Money
    url_pdf: str
