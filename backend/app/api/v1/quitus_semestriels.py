"""Quitus de début de semestre (US06, US12) : condition du dépôt de demande (US02)."""

import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.exceptions import BusinessError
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
    out.preuve_disponible = bool(quitus.preuve_paiement)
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


@router.post("/{quitus_id}/preuve-paiement", response_model=QuitusSemestrielOut)
async def joindre_preuve(
    quitus_id: uuid.UUID,
    fichier: UploadFile = File(...),
    user: Utilisateur = Depends(require_roles(Role.ETUDIANT)),
    db: Session = Depends(get_db),
):
    """L'étudiant joint la photo de son reçu de versement (avant décision)."""
    contenu = await fichier.read()
    service = QuitusSemestrielService(db)
    quitus = service.joindre_preuve(
        user, quitus_id, fichier.filename or "preuve.jpg", contenu
    )
    return _sortie(quitus, db.get(Etudiant, user.id))


@router.get("/{quitus_id}/preuve-paiement")
def voir_preuve(
    quitus_id: uuid.UUID,
    user: Utilisateur = Depends(
        require_roles(
            Role.ETUDIANT, Role.COMPTABLE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG
        )
    ),
    db: Session = Depends(get_db),
):
    """Photo de la preuve de versement : l'étudiant ne voit que la sienne."""
    service = QuitusSemestrielService(db)
    quitus = db.get(QuitusSemestriel, quitus_id)
    if quitus is None:
        raise BusinessError(404, "QUITUS_INTROUVABLE", "Quitus inconnu.")
    if user.role == Role.ETUDIANT and quitus.etudiant_id != user.id:
        raise BusinessError(403, "ACCES_REFUSE", "Ce quitus n'est pas le vôtre.")
    chemin = service.obtenir_preuve(quitus_id)
    media = "application/pdf" if chemin.suffix.lower() == ".pdf" else "image/jpeg"
    return FileResponse(chemin, media_type=media, filename=chemin.name)
