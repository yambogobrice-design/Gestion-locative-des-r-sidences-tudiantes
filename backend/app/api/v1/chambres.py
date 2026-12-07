"""Chambres : création et liste (US01, US03)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role, TypeChambre
from app.schemas.chambre import ChambreCreate, ChambreMaintenanceUpdate, ChambreOut
from app.schemas.common import Page
from app.services.chambre_service import ChambreService

router = APIRouter(prefix="/chambres", tags=["Chambres"])


@router.post("", response_model=ChambreOut, status_code=201)
def creer_chambre(
    body: ChambreCreate,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    return ChambreService(db).creer(user, body)


@router.get("", response_model=Page[ChambreOut])
def lister_chambres(
    campus_id: uuid.UUID | None = Query(None),
    batiment_id: uuid.UUID | None = Query(None),
    type_chambre: TypeChambre | None = Query(None),
    disponible: bool | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    _: Utilisateur = Depends(
        require_roles(Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG, Role.CONCIERGE)
    ),
    db: Session = Depends(get_db),
):
    items, total = ChambreService(db).lister(
        campus_id, batiment_id, type_chambre, disponible, page, taille
    )
    return Page[ChambreOut](items=items, page=page, taille=taille, total=total)


@router.patch("/{chambre_id}/maintenance", response_model=ChambreOut)
def basculer_maintenance(
    chambre_id: uuid.UUID,
    body: ChambreMaintenanceUpdate,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    return ChambreService(db).basculer_maintenance(user, chambre_id, body.en_maintenance)
