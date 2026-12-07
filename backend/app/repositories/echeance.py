"""Échéances de loyer et calcul des impayés (US04, US05, US13)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attribution, Batiment, Chambre, DemandeLogement, EcheanceLoyer


class EcheanceRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, echeance_id: uuid.UUID) -> EcheanceLoyer | None:
        return self.db.get(EcheanceLoyer, echeance_id)

    def get_by_attribution_periode(
        self, attribution_id: uuid.UUID, periode: str
    ) -> EcheanceLoyer | None:
        return self.db.scalars(
            select(EcheanceLoyer).where(
                EcheanceLoyer.attribution_id == attribution_id,
                EcheanceLoyer.periode_concernee == periode,
            )
        ).first()

    def list_by_attribution(self, attribution_id: uuid.UUID) -> list[EcheanceLoyer]:
        return list(
            self.db.scalars(
                select(EcheanceLoyer)
                .where(EcheanceLoyer.attribution_id == attribution_id)
                .order_by(EcheanceLoyer.date_echeance)
            ).all()
        )

    def list_campus(
        self,
        campus_id: uuid.UUID,
        mois: str | None = None,
        date_ref: date | None = None,
    ) -> list[EcheanceLoyer]:
        """Échéances des attributions actives d'un campus, options mois/date."""
        conditions = [Attribution.active.is_(True), Batiment.campus_id == campus_id]
        base = (
            select(EcheanceLoyer)
            .join(Attribution, EcheanceLoyer.attribution_id == Attribution.id)
            .join(Chambre, Attribution.chambre_id == Chambre.id)
            .join(Batiment, Chambre.batiment_id == Batiment.id)
        )
        if mois is not None:
            annee, num_mois = int(mois[:4]), int(mois[5:])
            debut = date(annee, num_mois, 1)
            fin = date(annee + (num_mois == 12), (num_mois % 12) + 1, 1)
            conditions.append(EcheanceLoyer.date_echeance >= debut)
            conditions.append(EcheanceLoyer.date_echeance < fin)
        if date_ref is not None:
            conditions.append(EcheanceLoyer.date_echeance < date_ref)
        return list(
            self.db.scalars(
                base.options(
                    selectinload(EcheanceLoyer.attribution).selectinload(
                        Attribution.demande
                    )
                ).where(*conditions)
            ).all()
        )

    def list_by_etudiant(
        self, etudiant_id: uuid.UUID, mois: str | None = None
    ) -> list[EcheanceLoyer]:
        """Échéances des attributions actives d'un étudiant, option mois."""
        conditions = [
            Attribution.active.is_(True),
            DemandeLogement.etudiant_id == etudiant_id,
        ]
        base = (
            select(EcheanceLoyer)
            .join(Attribution, EcheanceLoyer.attribution_id == Attribution.id)
            .join(DemandeLogement, Attribution.demande_id == DemandeLogement.id)
        )
        if mois is not None:
            annee, num_mois = int(mois[:4]), int(mois[5:])
            debut = date(annee, num_mois, 1)
            fin = date(annee + (num_mois == 12), (num_mois % 12) + 1, 1)
            conditions.append(EcheanceLoyer.date_echeance >= debut)
            conditions.append(EcheanceLoyer.date_echeance < fin)
        return list(
            self.db.scalars(
                base.options(
                    selectinload(EcheanceLoyer.attribution).selectinload(
                        Attribution.demande
                    )
                ).where(*conditions)
            ).all()
        )

    def impayees(
        self, campus_id: uuid.UUID, au: date
    ) -> list[tuple[EcheanceLoyer, Decimal]]:
        """Échéances échues à la date `au` dont le solde reste positif.

        Le solde est recalculé ici (montant dû moins versements de loyer).
        """
        from app.models import Paiement

        echeances = self.list_campus(campus_id, date_ref=au)
        result: list[tuple[EcheanceLoyer, Decimal]] = []
        for echeance in echeances:
            verse = (
                self.db.scalar(
                    select(func.coalesce(func.sum(Paiement.montant), 0)).where(
                        Paiement.echeance_id == echeance.id
                    )
                )
                or 0
            )
            solde = echeance.montant_du - Decimal(verse)
            if solde > 0:
                result.append((echeance, solde))
        return result
