"""Attributions de chambres (US03) et liste pour le constat (US09)."""

import uuid
from datetime import datetime

from pydantic import BaseModel

from app.schemas.common import ORMModel


class AttributionCreate(BaseModel):
    demande_id: uuid.UUID
    chambre_id: uuid.UUID


class AttributionCreeeOut(ORMModel):
    id: uuid.UUID
    demande_id: uuid.UUID
    chambre_id: uuid.UUID
    date_attribution: datetime
    statut_demande: str
    places_disponibles: int


class AttributionOut(ORMModel):
    id: uuid.UUID
    demande_id: uuid.UUID
    chambre_id: uuid.UUID
    date_attribution: datetime
    active: bool
    cles_remises: bool
    campus_id: uuid.UUID
    batiment_code: str
    chambre_numero: str
    etudiant_id: uuid.UUID
    etudiant_nom: str
    etudiant_prenom: str
    matricule: str
