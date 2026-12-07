"""Référentiels : campus et bâtiments (US01, US02, US03)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.common import Page
from app.schemas.referentiel import BatimentOut, CampusOut
from app.services.referentiel_service import ReferentielService

router = APIRouter(tags=["Référentiels"])

PROFILS_REFERENTIEL = (
    Role.ETUDIANT,
    Role.GESTIONNAIRE_DSG,
    Role.RESPONSABLE_DSG,
    Role.CONCIERGE,
    Role.COMPTABLE,
)


@router.get("/campus", response_model=Page[CampusOut])
def lister_campus(
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    _: Utilisateur = Depends(require_roles(*PROFILS_REFERENTIEL)),
    db: Session = Depends(get_db),
):
    items, total = ReferentielService(db).lister_campus(page, taille)
    return Page[CampusOut](items=items, page=page, taille=taille, total=total)


@router.get("/batiments", response_model=Page[BatimentOut])
def lister_batiments(
    campus_id: uuid.UUID = Query(...),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    _: Utilisateur = Depends(require_roles(*PROFILS_REFERENTIEL)),
    db: Session = Depends(get_db),
):
    items, total = ReferentielService(db).lister_batiments(campus_id, page, taille)
    return Page[BatimentOut](items=items, page=page, taille=taille, total=total)
