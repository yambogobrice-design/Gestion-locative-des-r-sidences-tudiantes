"""Attestations « à jour » (US12)."""

import uuid
from datetime import date

from pydantic import BaseModel, field_validator

from app.schemas.common import ORMModel
from app.schemas.demande import valider_annee


class AttestationCreate(BaseModel):
    etudiant_id: uuid.UUID
    annee_concernee: str

    _valider_annee = field_validator("annee_concernee")(valider_annee)


class AttestationOut(ORMModel):
    id: uuid.UUID
    etudiant_id: uuid.UUID
    numero_attestation: str
    annee_concernee: str
    date_delivrance: date
    est_valide: bool
