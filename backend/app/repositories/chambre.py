"""Chambres : requêtes et filtres (US01, US03)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attribution, Chambre
from app.models.enums import TypeChambre


class ChambreRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, chambre_id: uuid.UUID) -> Chambre | None:
        return self.db.get(Chambre, chambre_id)

    def get_by_numero(
        self, batiment_id: uuid.UUID, numero: str
    ) -> Chambre | None:
        return self.db.scalars(
            select(Chambre).where(
                Chambre.batiment_id == batiment_id, Chambre.numero == numero
            )
        ).first()

    def list(
        self,
        campus_id: uuid.UUID | None = None,
        batiment_id: uuid.UUID | None = None,
        type_chambre: TypeChambre | None = None,
        disponible: bool | None = None,
        page: int = 1,
        taille: int = 20,
    ) -> tuple[list[Chambre], int]:
        from app.models import Batiment

        conditions = []
        if batiment_id is not None:
            conditions.append(Chambre.batiment_id == batiment_id)
        if campus_id is not None:
            conditions.append(Batiment.campus_id == campus_id)
        if type_chambre is not None:
            conditions.append(Chambre.type_chambre == type_chambre)
        if disponible is not None:
            conditions.append(
                (Chambre.places_disponibles > 0) & Chambre.en_maintenance.is_(False)
                if disponible
                else (Chambre.places_disponibles == 0) | Chambre.en_maintenance.is_(True)
            )

        base = select(Chambre).options(
            selectinload(Chambre.batiment),
            selectinload(Chambre.attributions).selectinload(Attribution.demande),
            selectinload(Chambre.attributions).selectinload(Attribution.etats_des_lieux),
        )
        base_compte = select(func.count()).select_from(Chambre)
        if campus_id is not None:
            base = base.join(Batiment, Chambre.batiment_id == Batiment.id)
            base_compte = base_compte.join(
                Batiment, Chambre.batiment_id == Batiment.id
            )

        total = self.db.scalar(base_compte.where(*conditions)) or 0
        rows = self.db.scalars(
            base.where(*conditions)
            .order_by(Chambre.batiment_id, Chambre.numero)
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total
