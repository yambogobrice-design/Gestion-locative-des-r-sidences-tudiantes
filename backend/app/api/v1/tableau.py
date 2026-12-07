"""Tableau de bord d'occupation et d'impayés (US05)."""

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.tableau import TableauBordOut
from app.services.tableau_service import TableauService

router = APIRouter(prefix="/tableau-de-bord", tags=["Tableau de bord"])


@router.get("", response_model=TableauBordOut)
def tableau_de_bord(
    campus_id: uuid.UUID = Query(...),
    au: date | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    _: Utilisateur = Depends(
        require_roles(Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG)
    ),
    db: Session = Depends(get_db),
):
    return TableauService(db).tableau(
        campus_id, au or date.today(), page, taille
    )
