"""États des lieux (US09)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import EtatDesLieux
from app.models.enums import TypeEtatDesLieux


class EtatRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_type(
        self, attribution_id: uuid.UUID, type_etat: TypeEtatDesLieux
    ) -> EtatDesLieux | None:
        return self.db.scalars(
            select(EtatDesLieux).where(
                EtatDesLieux.attribution_id == attribution_id,
                EtatDesLieux.type == type_etat,
            )
        ).first()

    def list_by_attribution(
        self,
        attribution_id: uuid.UUID,
        type_etat: TypeEtatDesLieux | None = None,
    ) -> list[EtatDesLieux]:
        conditions = [EtatDesLieux.attribution_id == attribution_id]
        if type_etat is not None:
            conditions.append(EtatDesLieux.type == type_etat)
        return list(
            self.db.scalars(
                select(EtatDesLieux)
                .where(*conditions)
                .order_by(EtatDesLieux.date_constat)
            ).all()
        )
