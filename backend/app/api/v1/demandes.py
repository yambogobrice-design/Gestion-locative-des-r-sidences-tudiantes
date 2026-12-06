"""Demandes de logement : dépôt, suivi et décision (US02, US03)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role, StatutDemande
from app.schemas.common import Page
from app.schemas.demande import (
    DemandeCreate,
    DemandeGestionnaireOut,
    DemandeOut,
    DemandeStatutUpdate,
)
from app.services.demande_service import DemandeService

router = APIRouter(prefix="/demandes", tags=["Demandes"])


@router.post("", response_model=DemandeOut, status_code=201)
def deposer_demande(
    body: DemandeCreate,
    user: Utilisateur = Depends(require_roles(Role.ETUDIANT)),
    db: Session = Depends(get_db),
):
    return DemandeService(db).deposer(user, body)


@router.get("/miennes", response_model=Page[DemandeOut])
def lister_mes_demandes(
    annee_universitaire: str | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(require_roles(Role.ETUDIANT)),
    db: Session = Depends(get_db),
):
    items, total = DemandeService(db).lister_miennes(
        user.id, annee_universitaire, page, taille
    )
    return Page[DemandeOut](items=items, page=page, taille=taille, total=total)


@router.get("", response_model=Page[DemandeGestionnaireOut])
def lister_demandes(
    campus_id: uuid.UUID | None = Query(None),
    statut: StatutDemande | None = Query(None),
    annee_universitaire: str | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    _: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    items, total = DemandeService(db).lister(
        campus_id, statut, annee_universitaire, page, taille
    )
    return Page[DemandeGestionnaireOut](
        items=[
            DemandeGestionnaireOut(
                **DemandeOut.model_validate(d).model_dump(),
                etudiant_nom=d.etudiant.utilisateur.nom,
                etudiant_prenom=d.etudiant.utilisateur.prenom,
                matricule=d.etudiant.matricule,
            )
            for d in items
        ],
        page=page,
        taille=taille,
        total=total,
    )


@router.patch("/{demande_id}/statut", response_model=DemandeOut)
def changer_statut(
    demande_id: uuid.UUID,
    body: DemandeStatutUpdate,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    return DemandeService(db).changer_statut(
        user, demande_id, body.statut, body.motif
    )
