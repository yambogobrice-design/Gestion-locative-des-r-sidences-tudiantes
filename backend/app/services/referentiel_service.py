"""Référentiels : campus et bâtiments (US01, US02, US03)."""

import uuid

from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.repositories.campus import BatimentRepository, CampusRepository


class ReferentielService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.campus = CampusRepository(db)
        self.batiments = BatimentRepository(db)

    def lister_campus(self, page: int, taille: int):
        return self.campus.list(page, taille)

    def lister_batiments(self, campus_id: uuid.UUID, page: int, taille: int):
        if self.campus.get(campus_id) is None:
            raise BusinessError(404, "CAMPUS_INTROUVABLE", "Campus inconnu.")
        return self.batiments.list_by_campus(campus_id, page, taille)
