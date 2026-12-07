"""Attributions de chambres (US03) et liste pour le constat (US09)."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class AttributionCreate(BaseModel):
    demande_id: uuid.UUID
    chambre_id: uuid.UUID
    # Dérogations décidées par le gestionnaire en cas de manque de places.
    derogation_mixite: bool = False
    derogation_type: bool = False
    # Occupation exceptionnelle : date de fin et personne habilitée qui l'autorise.
    date_sortie_prevue: date | None = None
    autorise_par: str | None = Field(default=None, max_length=200)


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
    # Vrai quand le concierge a réceptionné et validé le dossier.
    dossier_valide: bool = False
    campus_id: uuid.UUID
    batiment_code: str
    chambre_numero: str
    etudiant_id: uuid.UUID
    etudiant_nom: str
    etudiant_prenom: str
    matricule: str
    reference_suivi: str | None = None
    date_sortie_prevue: date | None = None
    date_entree_effective: date | None = None
    # Vrai dès que l'état des lieux de sortie est enregistré (place libérée).
    sortie_constatee: bool = False


class PhotoEntreeOut(BaseModel):
    nom: str
    url: str
