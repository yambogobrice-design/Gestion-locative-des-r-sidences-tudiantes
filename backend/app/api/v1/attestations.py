"""Attestations « à jour » (US12)."""

import uuid

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.repositories.attestation import AttestationRepository
from app.schemas.attestation import AttestationCreate, AttestationOut
from app.services.attestation_service import AttestationService

router = APIRouter(prefix="/attestations", tags=["Attestations"])


@router.post("", response_model=AttestationOut, status_code=201)
def delivrer_attestation(
    body: AttestationCreate,
    response: Response,
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    # Une attestation valide existante est renvoyée en 200 (L2 §4.1).
    attestation, creee = AttestationService(db).delivrer(
        user, body.etudiant_id, body.annee_concernee
    )
    if not creee:
        response.status_code = 200
    return attestation


@router.get("", response_model=list[AttestationOut])
def lister_attestations(
    etudiant_id: uuid.UUID | None = Query(None),
    user: Utilisateur = Depends(require_roles(Role.COMPTABLE)),
    db: Session = Depends(get_db),
):
    """Attestations déjà délivrées (écran comptable)."""
    return AttestationRepository(db).lister(etudiant_id)
