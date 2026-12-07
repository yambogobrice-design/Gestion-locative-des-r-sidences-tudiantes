"""Notifications internes : événements du parcours signalés au profil connecté."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.notification import NotificationOut, NotificationsLues
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])

PROFILS = (
    Role.ETUDIANT,
    Role.COMPTABLE,
    Role.CONCIERGE,
    Role.GESTIONNAIRE_DSG,
    Role.RESPONSABLE_DSG,
)


@router.get("", response_model=list[NotificationOut])
def lister_notifications(
    non_lues: bool | None = Query(None),
    user: Utilisateur = Depends(require_roles(*PROFILS)),
    db: Session = Depends(get_db),
):
    return NotificationService(db).lister(user, non_lues)


@router.get("/compte-non-lues")
def compte_non_lues(
    user: Utilisateur = Depends(require_roles(*PROFILS)),
    db: Session = Depends(get_db),
):
    return {"compte": NotificationService(db).compte_non_lues(user)}


@router.post("/lues", status_code=204)
def marquer_lues(
    body: NotificationsLues,
    user: Utilisateur = Depends(require_roles(*PROFILS)),
    db: Session = Depends(get_db),
):
    """Marque comme lues les notifications indiquées ; toutes si aucune n'est fournie."""
    NotificationService(db).marquer_lues(user, body.ids)
