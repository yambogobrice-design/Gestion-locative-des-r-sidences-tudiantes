"""Paiements de loyer et de caution, reçus PDF (US04)."""

import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.exceptions import BusinessError
from app.models import Paiement, Utilisateur
from app.models.enums import Role
from app.schemas.paiement import PaiementCreate, PaiementOut, SuiviPaiementOut
from app.services.paiement_service import PaiementService

router = APIRouter(prefix="/paiements", tags=["Paiements"])


@router.post("", response_model=PaiementOut, status_code=201)
def enregistrer_paiement(
    body: PaiementCreate,
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    paiement, solde = PaiementService(db).enregistrer(user, body)
    return PaiementOut(
        id=paiement.id,
        numero_recu=paiement.numero_recu,
        url_recu=f"/api/v1/paiements/{paiement.id}/recu",
        type=paiement.type,
        montant=paiement.montant,
        solde=solde,
        periode_concernee=paiement.periode_concernee,
        date_versement=paiement.date_versement,
    )


@router.get("/suivi", response_model=list[SuiviPaiementOut])
def suivre_paiements(
    user: Utilisateur = Depends(
        require_roles(
            Role.COMPTABLE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG, Role.ETUDIANT
        )
    ),
    db: Session = Depends(get_db),
):
    return PaiementService(db).suivi(user)


@router.get("/{paiement_id}/recu")
def telecharger_recu(
    paiement_id: uuid.UUID,
    user: Utilisateur = Depends(
        require_roles(Role.COMPTABLE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG, Role.ETUDIANT)
    ),
    db: Session = Depends(get_db),
):
    # L'étudiant ne télécharge que ses propres reçus (ENF-02).
    if user.role == Role.ETUDIANT:
        paiement = db.get(Paiement, paiement_id)
        if paiement is None:
            raise BusinessError(404, "PAIEMENT_INTROUVABLE", "Paiement inconnu.")
        if paiement.etudiant_id != user.id:
            raise BusinessError(
                403, "ACCES_REFUSE", "Ce reçu ne vous appartient pas."
            )
    chemin = PaiementService(db).obtenir_recu(user, paiement_id)
    return FileResponse(
        chemin,
        media_type="application/pdf",
        filename=f"recu_{paiement_id}.pdf",
    )
