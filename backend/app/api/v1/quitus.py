"""Quitus de fin d'occupation (US06)."""

import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.quitus import QuitusCreate, QuitusOut
from app.services.quitus_service import QuitusService

router = APIRouter(prefix="/quitus", tags=["Quitus"])


@router.post("", response_model=QuitusOut, status_code=201)
def emettre_quitus(
    body: QuitusCreate,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    quitus = QuitusService(db).emettre(user, body.attribution_id)
    return QuitusOut(
        id=quitus.id,
        attribution_id=quitus.attribution_id,
        numero_quitus=quitus.numero_quitus,
        date_emission=quitus.date_emission,
        montant_restitue=quitus.montant_restitue,
        montant_retenu=quitus.montant_retenu,
        url_pdf=f"/api/v1/quitus/{quitus.id}/pdf",
    )


@router.get("/{quitus_id}/pdf")
def telecharger_pdf(
    quitus_id: uuid.UUID,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    chemin = QuitusService(db).obtenir_pdf(user, quitus_id)
    return FileResponse(
        chemin, media_type="application/pdf", filename=f"quitus_{quitus_id}.pdf"
    )
