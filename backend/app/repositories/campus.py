"""Référentiel des campus et bâtiments."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Batiment, Campus


class CampusRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, campus_id: uuid.UUID) -> Campus | None:
        return self.db.get(Campus, campus_id)

    def list(self, page: int = 1, taille: int = 20) -> tuple[list[Campus], int]:
        total = self.db.scalar(select(func.count()).select_from(Campus)) or 0
        rows = self.db.scalars(
            select(Campus)
            .order_by(Campus.nom)
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total


class BatimentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, batiment_id: uuid.UUID) -> Batiment | None:
        return self.db.get(Batiment, batiment_id)

    def list_by_campus(
        self, campus_id: uuid.UUID, page: int = 1, taille: int = 20
    ) -> tuple[list[Batiment], int]:
        filtre = Batiment.campus_id == campus_id
        total = (
            self.db.scalar(select(func.count()).select_from(Batiment).where(filtre)) or 0
        )
        rows = self.db.scalars(
            select(Batiment)
            .where(filtre)
            .order_by(Batiment.code)
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total
