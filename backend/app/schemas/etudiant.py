"""Fiches étudiantes consultées par le personnel (écrans DSG, concierge, comptable)."""

import uuid

from app.models.enums import StatutQuitusSemestriel
from app.schemas.common import ORMModel


class EtudiantOut(ORMModel):
    id: uuid.UUID
    matricule: str
    nom: str
    prenom: str
    email: str
    sexe: str | None = None
    annee_academique: str
    autorisation_acces_valide: bool
    # Dernier quitus semestriel déposé (US06), s'il existe.
    quitus_statut: StatutQuitusSemestriel | None = None
    quitus_reference: str | None = None
    quitus_semestre: str | None = None
