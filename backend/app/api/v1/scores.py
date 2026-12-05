"""Scores de risque de retard (US13)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.common import Page
from app.schemas.score import ScoreOut
from app.services.scoring_service import ScoringService

router = APIRouter(prefix="/scores-risque", tags=["Scores de risque"])

MOIS_RE = r"^\d{4}-(0[1-9]|1[0-2])$"


@router.get("", response_model=Page[ScoreOut])
def lister_scores(
    campus: uuid.UUID = Query(...),
    mois: str | None = Query(None, pattern=MOIS_RE),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    items, total = ScoringService(db).lister_campus(
        user, campus, mois, page, taille
    )
    return Page[ScoreOut](items=items, page=page, taille=taille, total=total)


@router.get("/{etudiant_id}", response_model=Page[ScoreOut])
def lister_scores_etudiant(
    etudiant_id: uuid.UUID,
    mois: str | None = Query(None, pattern=MOIS_RE),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    items, total = ScoringService(db).lister_etudiant(
        user, etudiant_id, mois, page, taille
    )
    return Page[ScoreOut](items=items, page=page, taille=taille, total=total)
