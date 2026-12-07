"""Passeport intelligent de chambre (US13) : proposition de retenue sur caution."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.models.enums import StatutAnalyseVisuelle

Categorie = Literal["tache", "rayure_fissure", "trou_casse", "autre"]
Gravite = Literal["LEGERE", "MOYENNE", "IMPORTANTE"]


class ConstatDecision(BaseModel):
    """Correction d'un constat par le concierge."""

    decision: Literal["CONFIRMER", "ECARTER"]
    motif: str | None = Field(default=None, max_length=500)
    categorie: Categorie | None = None
    gravite: Gravite | None = None


class ConstatAjout(BaseModel):
    """Dégradation vue sur place mais non détectée sur les photos."""

    zone: str = Field(min_length=1, max_length=50)
    categorie: Categorie
    gravite: Gravite
    motif: str | None = Field(default=None, max_length=500)


class ZoneVerifiee(BaseModel):
    """Zone non analysable (photo floue, manquante) contrôlée sur place."""

    zone: str = Field(min_length=1, max_length=50)
    paire: int = Field(ge=0)
    motif: str | None = Field(default=None, max_length=500)


class AnalyseAbandon(BaseModel):
    """Reprise des photos par le concierge avant l'envoi de la proposition."""

    motif: str | None = Field(default=None, max_length=500)


class AnalyseValidation(BaseModel):
    """Décision du gestionnaire DSG sur la retenue proposée."""

    decision: Literal["VALIDER", "REJETER"]
    motif: str | None = Field(default=None, max_length=500)
    # Montant retenu s'il diffère de la proposition (motif alors obligatoire).
    retenue_finale_fcfa: str | None = Field(default=None, pattern=r"^\d+(\.\d{1,2})?$")


class AnalyseVisuelleOut(BaseModel):
    id: uuid.UUID
    attribution_id: uuid.UUID
    statut: StatutAnalyseVisuelle
    constats: list[dict[str, Any]]
    zones: list[dict[str, Any]]
    zones_a_verifier: list[dict[str, Any]]
    caution_fcfa: str
    retenue_proposee_fcfa: str
    restitution_proposee_fcfa: str
    retenue_validee_fcfa: str | None = None
    version_methode: str
    version_bareme: str
    bareme_fictif: bool
    avertissements: list[str]
    historique_corrections: list[dict[str, Any]]
    motif_decision: str | None = None
    date_creation: datetime
    date_maj: datetime
