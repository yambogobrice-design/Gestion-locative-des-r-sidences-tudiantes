"""Demandes de logement : dépôt, suivi et décision (US02, US03)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.exceptions import BusinessError
from app.models import Utilisateur
from app.models.enums import Role, StatutDemande
from app.schemas.common import Page
from app.schemas.demande import (
    DemandeAnnulation,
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
    # Recherche libre : nom, prénom, matricule ou référence de dossier.
    recherche: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(
        require_roles(Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG, Role.CONCIERGE)
    ),
    db: Session = Depends(get_db),
):
    # Le concierge ne consulte que les dossiers de son campus (ENF-02).
    if user.role == Role.CONCIERGE:
        campus_id = user.campus_id
        if campus_id is None:
            raise BusinessError(
                403, "ACCES_REFUSE", "Aucun campus ne vous est affecté : accès impossible."
            )
    items, total = DemandeService(db).lister(
        campus_id, statut, annee_universitaire, recherche, page, taille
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


@router.post("/{demande_id}/annulation", response_model=DemandeOut)
def annuler_demande(
    demande_id: uuid.UUID,
    body: DemandeAnnulation | None = None,
    user: Utilisateur = Depends(require_roles(Role.ETUDIANT)),
    db: Session = Depends(get_db),
):
    """L'étudiant retire sa demande (avant validation par la DSG)."""
    return DemandeService(db).annuler(user, demande_id, body.motif if body else None)
