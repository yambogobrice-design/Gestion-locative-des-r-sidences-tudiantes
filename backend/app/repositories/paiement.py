"""Paiements de loyer et de caution (US04)."""

import uuid
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Paiement


class PaiementRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, paiement_id: uuid.UUID) -> Paiement | None:
        return self.db.get(Paiement, paiement_id)

    def get_by_reference(self, reference: str) -> Paiement | None:
        return self.db.scalars(
            select(Paiement).where(Paiement.reference_paiement == reference)
        ).first()

    def total_verse_echeance(self, echeance_id: uuid.UUID) -> Decimal:
        total = self.db.scalar(
            select(func.coalesce(func.sum(Paiement.montant), 0)).where(
                Paiement.echeance_id == echeance_id
            )
        )
        return Decimal(total or 0)

    def total_caution(self, attribution_id: uuid.UUID) -> Decimal:
        total = self.db.scalar(
            select(func.coalesce(func.sum(Paiement.montant), 0)).where(
                Paiement.attribution_id == attribution_id,
                Paiement.type == "CAUTION",
            )
        )
        return Decimal(total or 0)

    def list_by_echeance(self, echeance_id: uuid.UUID) -> list[Paiement]:
        return list(
            self.db.scalars(
                select(Paiement)
                .where(Paiement.echeance_id == echeance_id)
                .order_by(Paiement.date_versement)
            ).all()
        )

    def count_numero_annee(self, annee: int) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(Paiement)
                .where(Paiement.numero_recu.like(f"RECU-{annee}-%"))
            )
            or 0
        )
