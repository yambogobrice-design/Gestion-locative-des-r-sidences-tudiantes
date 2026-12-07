"""Tableau de bord d'occupation et d'impayés (US05)."""

import uuid
from datetime import date

from pydantic import BaseModel

from app.schemas.common import Money, ORMModel, Page


class BatimentStatOut(ORMModel):
    batiment_id: uuid.UUID
    code: str
    capacite: int
    places_allouees: int
    places_libres: int


class TypeChambreStatOut(BaseModel):
    capacite: int
    places_libres: int
    chambres_en_maintenance: int = 0


class ImpayeOut(ORMModel):
    etudiant_id: uuid.UUID
    matricule: str
    nom: str
    prenom: str
    batiment: str
    chambre: str
    periode_concernee: str
    date_echeance: date
    montant_du: Money
    solde: Money


class ImpayesOut(BaseModel):
    compte: int
    montant_total: Money
    detail: Page[ImpayeOut]


class TableauBordOut(BaseModel):
    campus_id: uuid.UUID
    capacite: int
    places_allouees: int
    places_libres: int
    taux_allocation: float
    par_batiment: list[BatimentStatOut]
    demandes_en_attente: int
    impayes: ImpayesOut
    # Ajouts du tableau de bord étendu (statistiques par type et maintenance).
    par_type: dict[str, TypeChambreStatOut] = {}
    chambres_en_maintenance: int = 0
