"""Scores de risque de retard (US13)."""

import uuid
from datetime import date, datetime

from app.models.enums import NiveauRisque
from app.schemas.common import ORMModel


class ScoreOut(ORMModel):
    etudiant_id: uuid.UUID
    echeance_id: uuid.UUID
    periode_concernee: str
    date_echeance: date
    probabilite_retard: float
    niveau: NiveauRisque
    version_modele: str
    date_calcul: datetime
