"""Attributions de chambres (US03, US09, US06)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attribution, Chambre, DemandeLogement, Etudiant


class AttributionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, attribution_id: uuid.UUID) -> Attribution | None:
        return self.db.get(Attribution, attribution_id)

    def get_detail(self, attribution_id: uuid.UUID) -> Attribution | None:
        return self.db.scalars(
            select(Attribution)
            .options(
                selectinload(Attribution.chambre).selectinload(Chambre.batiment),
                selectinload(Attribution.demande)
                .selectinload(DemandeLogement.etudiant)
                .selectinload(Etudiant.utilisateur),
            )
            .where(Attribution.id == attribution_id)
        ).first()

    def get_by_demande(self, demande_id: uuid.UUID) -> Attribution | None:
        return self.db.scalars(
            select(Attribution).where(Attribution.demande_id == demande_id)
        ).first()

    def list_active_by_etudiant(self, etudiant_id: uuid.UUID) -> list[Attribution]:
        return list(
            self.db.scalars(
                select(Attribution)
                .join(DemandeLogement, Attribution.demande_id == DemandeLogement.id)
                .where(
                    DemandeLogement.etudiant_id == etudiant_id,
                    Attribution.active.is_(True),
                )
            ).all()
        )

    def list(
        self,
        campus_id: uuid.UUID | None = None,
        actives: bool | None = None,
        chambre_id: uuid.UUID | None = None,
        page: int = 1,
        taille: int = 20,
    ) -> tuple[list[Attribution], int]:
        from app.models import Batiment

        conditions = []
        join_batiment = campus_id is not None
        if actives is not None:
            conditions.append(Attribution.active.is_(actives))
        if chambre_id is not None:
            conditions.append(Attribution.chambre_id == chambre_id)
        if campus_id is not None:
            conditions.append(Batiment.campus_id == campus_id)

        base = select(Attribution)
        base_compte = select(func.count()).select_from(Attribution)
        if join_batiment:
            base = base.join(Chambre, Attribution.chambre_id == Chambre.id).join(
                Batiment, Chambre.batiment_id == Batiment.id
            )
            base_compte = base_compte.join(
                Chambre, Attribution.chambre_id == Chambre.id
            ).join(Batiment, Chambre.batiment_id == Batiment.id)

        total = self.db.scalar(base_compte.where(*conditions)) or 0
        rows = self.db.scalars(
            base.options(
                selectinload(Attribution.chambre).selectinload(Chambre.batiment),
                selectinload(Attribution.demande)
                .selectinload(DemandeLogement.etudiant)
                .selectinload(Etudiant.utilisateur),
                selectinload(Attribution.etats_des_lieux),
            )
            .where(*conditions)
            .order_by(Attribution.date_attribution.desc())
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total
