"""Quitus de début de semestre (US06, US12) : condition du dépôt de demande (US02)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Etudiant, QuitusSemestriel, Utilisateur
from app.models.enums import Role, StatutQuitusSemestriel
from app.schemas.common import Page
from app.schemas.quitus_semestriel import (
    QuitusSemestrielCreate,
    QuitusSemestrielOut,
    QuitusSemestrielValidation,
)
from app.services.quitus_semestriel_service import QuitusSemestrielService

router = APIRouter(prefix="/quitus-semestriels", tags=["Quitus semestriels"])


def _sortie(quitus: QuitusSemestriel, etudiant: Etudiant | None) -> QuitusSemestrielOut:
    out = QuitusSemestrielOut.model_validate(quitus)
    if etudiant is not None:
        out.etudiant_nom = etudiant.utilisateur.nom
        out.etudiant_prenom = etudiant.utilisateur.prenom
        out.matricule = etudiant.matricule
    return out


@router.post("", response_model=QuitusSemestrielOut, status_code=201)
def soumettre_quitus(
    body: QuitusSemestrielCreate,
    user: Utilisateur = Depends(require_roles(Role.ETUDIANT)),
    db: Session = Depends(get_db),
):
    service = QuitusSemestrielService(db)
    quitus = service.soumettre(user, body)
    return _sortie(quitus, db.get(Etudiant, user.id))


@router.get("", response_model=Page[QuitusSemestrielOut])
def lister_quitus(
    semestre: str | None = Query(None, pattern=r"^\d{4}-\d{4}-S[12]$"),
    statut: StatutQuitusSemestriel | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(
        require_roles(
            Role.ETUDIANT, Role.COMPTABLE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG
        )
    ),
    db: Session = Depends(get_db),
):
    service = QuitusSemestrielService(db)
    items, total = service.lister(user, semestre, statut, page, taille)
    etudiants = service.identites({q.etudiant_id for q in items})
    return Page[QuitusSemestrielOut](
        items=[_sortie(q, etudiants.get(q.etudiant_id)) for q in items],
        page=page,
        taille=taille,
        total=total,
    )


@router.post("/{quitus_id}/validation", response_model=QuitusSemestrielOut)
def decider_quitus(
    quitus_id: uuid.UUID,
    body: QuitusSemestrielValidation,
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    service = QuitusSemestrielService(db)
    quitus = service.decider(user, quitus_id, body)
    return _sortie(quitus, db.get(Etudiant, quitus.etudiant_id))
