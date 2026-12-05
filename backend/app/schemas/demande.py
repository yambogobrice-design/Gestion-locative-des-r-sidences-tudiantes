"""Demandes de logement : dépôt, suivi et décision (US02, US03)."""

import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.models.enums import StatutDemande, TypeChambre
from app.schemas.common import ORMModel

ANNEE_RE = re.compile(r"^\d{4}-\d{4}$")


def valider_annee(v: str) -> str:
    if not ANNEE_RE.match(v) or int(v[:4]) + 1 != int(v[5:]):
        raise ValueError(
            "L'année universitaire doit être au format AAAA-AAAA (années consécutives)."
        )
    return v


class DemandeCreate(BaseModel):
    annee_universitaire: str
    campus_id: uuid.UUID
    type_chambre_souhaite: TypeChambre
    renouvellement: bool = False
    avec_caution: bool

    _valider_annee = field_validator("annee_universitaire")(valider_annee)


class DemandeOut(ORMModel):
    id: uuid.UUID
    reference_suivi: str
    etudiant_id: uuid.UUID
    campus_id: uuid.UUID
    annee_universitaire: str
    type_chambre_souhaite: TypeChambre
    renouvellement: bool
    avec_caution: bool
    statut: StatutDemande
    date_depot: datetime


class DemandeGestionnaireOut(DemandeOut):
    etudiant_nom: str
    etudiant_prenom: str
    matricule: str


class DemandeStatutUpdate(BaseModel):
    statut: Literal["VALIDEE", "REJETEE"]
    motif: str | None = Field(default=None, max_length=500)
