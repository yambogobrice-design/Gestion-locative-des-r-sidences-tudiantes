"""Quitus de fin d'occupation (US06)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Quitus


class QuitusRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, quitus_id: uuid.UUID) -> Quitus | None:
        return self.db.get(Quitus, quitus_id)

    def get_by_attribution(self, attribution_id: uuid.UUID) -> Quitus | None:
        return self.db.scalars(
            select(Quitus).where(Quitus.attribution_id == attribution_id)
        ).first()

    def count_numero_annee(self, annee: int) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(Quitus)
                .where(Quitus.numero_quitus.like(f"QUIT-{annee}-%"))
            )
            or 0
        )
