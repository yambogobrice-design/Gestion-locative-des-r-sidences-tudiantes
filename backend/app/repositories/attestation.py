"""Attestations « à jour » (US12)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AttestationAJour


class AttestationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, attestation_id: uuid.UUID) -> AttestationAJour | None:
        return self.db.get(AttestationAJour, attestation_id)

    def get_valide(
        self, etudiant_id: uuid.UUID, annee_concernee: str
    ) -> AttestationAJour | None:
        return self.db.scalars(
            select(AttestationAJour).where(
                AttestationAJour.etudiant_id == etudiant_id,
                AttestationAJour.annee_concernee == annee_concernee,
                AttestationAJour.est_valide.is_(True),
            )
        ).first()

    def lister(self, etudiant_id: uuid.UUID | None = None) -> list[AttestationAJour]:
        requete = select(AttestationAJour).order_by(
            AttestationAJour.date_delivrance.desc(),
            AttestationAJour.numero_attestation.desc(),
        )
        if etudiant_id is not None:
            requete = requete.where(AttestationAJour.etudiant_id == etudiant_id)
        return list(self.db.scalars(requete).all())

    def count_total(self) -> int:
        return (
            self.db.scalar(select(func.count()).select_from(AttestationAJour)) or 0
        )
