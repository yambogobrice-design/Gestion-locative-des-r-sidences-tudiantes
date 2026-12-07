"""Paiements de loyer et de caution (US04)."""

import re
import uuid
from datetime import date

from pydantic import BaseModel, Field, field_validator

from app.models.enums import TypePaiement
from app.schemas.common import Money, ORMModel

PERIODE_RE = re.compile(r"^\d{4}-\d{4}-S[12]$")


class PaiementCreate(BaseModel):
    etudiant_id: uuid.UUID
    attribution_id: uuid.UUID | None = None
    type: TypePaiement
    montant: Money
    periode_concernee: str
    date_versement: date
    reference_paiement: str = Field(min_length=1, max_length=50)

    @field_validator("periode_concernee")
    @classmethod
    def _valider_periode(cls, v: str) -> str:
        if not PERIODE_RE.match(v):
            raise ValueError(
                "La période doit être au format AAAA-AAAA-S1 ou AAAA-AAAA-S2."
            )
        return v


class PaiementOut(ORMModel):
    id: uuid.UUID
    numero_recu: str
    url_recu: str
    type: TypePaiement
    montant: Money
    solde: Money
    periode_concernee: str | None = None
    date_versement: date


class SuiviPaiementOut(BaseModel):
    """Ligne de suivi : une échéance de loyer ou la caution d'une attribution."""

    id: str
    etudiant_id: uuid.UUID
    attribution_id: uuid.UUID
    chambre: str
    nature: TypePaiement
    periode_concernee: str | None = None
    date_echeance: date | None = None
    montant_du: Money
    montant_verse: Money
    solde: Money
    statut: str  # EN_ATTENTE, PARTIEL ou REGLE
    numero_recu: str | None = None
    paiement_id: uuid.UUID | None = None
    date_versement: date | None = None
