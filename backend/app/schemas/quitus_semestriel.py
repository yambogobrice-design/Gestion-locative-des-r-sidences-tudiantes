"""Quitus de début de semestre : dépôt (US06) et décision du comptable (US12)."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.enums import StatutQuitusSemestriel
from app.schemas.common import Money, ORMModel


class QuitusSemestrielCreate(BaseModel):
    semestre: str = Field(pattern=r"^\d{4}-\d{4}-S[12]$")
    montant_declare: Money = Field(gt=0)
    reference_versement: str = Field(min_length=3, max_length=50)


class QuitusSemestrielValidation(BaseModel):
    decision: Literal["VALIDER", "REFUSER"]
    motif: str | None = Field(default=None, max_length=500)


class QuitusSemestrielOut(ORMModel):
    id: uuid.UUID
    etudiant_id: uuid.UUID
    semestre: str
    montant_declare: Money
    reference_versement: str
    statut: StatutQuitusSemestriel
    date_soumission: datetime
    date_decision: datetime | None = None
    paiement_id: uuid.UUID | None = None
    motif: str | None = None
    # Vrai si l'étudiant a joint une photo de sa preuve de versement.
    preuve_disponible: bool = False
    # Identité de l'étudiant, utile à l'écran du comptable.
    etudiant_nom: str | None = None
    etudiant_prenom: str | None = None
    matricule: str | None = None
