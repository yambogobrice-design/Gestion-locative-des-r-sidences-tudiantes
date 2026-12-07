"""États des lieux d'entrée et de sortie (US09)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role, TypeEtatDesLieux
from app.schemas.etat import EtatCreate, EtatOut
from app.services.etat_service import EtatService

router = APIRouter(
    prefix="/attributions/{attribution_id}/etats-des-lieux", tags=["États des lieux"]
)


@router.post("", response_model=EtatOut, status_code=201)
def creer_etat(
    attribution_id: uuid.UUID,
    body: EtatCreate,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    return EtatService(db).creer(user, attribution_id, body)


@router.get("", response_model=list[EtatOut])
def lister_etats(
    attribution_id: uuid.UUID,
    type: TypeEtatDesLieux | None = Query(None),
    user: Utilisateur = Depends(
        require_roles(Role.CONCIERGE, Role.GESTIONNAIRE_DSG)
    ),
    db: Session = Depends(get_db),
):
    return EtatService(db).lister(user, attribution_id, type)
