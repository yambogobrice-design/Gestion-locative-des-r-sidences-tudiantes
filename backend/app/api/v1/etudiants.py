"""Étudiants : liste consultée par le personnel (ENF-02 : pas d'accès étudiant)."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.common import Page
from app.schemas.etudiant import EtudiantOut
from app.services.etudiant_service import EtudiantService

router = APIRouter(prefix="/etudiants", tags=["Étudiants"])


@router.get("", response_model=Page[EtudiantOut])
def lister_etudiants(
    # Recherche libre : nom, prénom ou matricule.
    recherche: str | None = Query(None, max_length=100),
    page: int = Query(1, ge=1),
    taille: int = Query(50, ge=1, le=500),
    _: Utilisateur = Depends(
        require_roles(
            Role.GESTIONNAIRE_DSG,
            Role.RESPONSABLE_DSG,
            Role.CONCIERGE,
            Role.COMPTABLE,
        )
    ),
    db: Session = Depends(get_db),
):
    items, total = EtudiantService(db).lister(page, taille, recherche)
    return Page[EtudiantOut](items=items, page=page, taille=taille, total=total)
