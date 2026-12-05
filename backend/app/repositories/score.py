"""Scores de risque de retard (US13)."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ScoreRisqueRetard


class ScoreRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_echeance_version(
        self, echeance_id: uuid.UUID, version: str
    ) -> ScoreRisqueRetard | None:
        return self.db.scalars(
            select(ScoreRisqueRetard).where(
                ScoreRisqueRetard.echeance_id == echeance_id,
                ScoreRisqueRetard.version_modele == version,
            )
        ).first()

    def remplacer(
        self,
        echeance_id: uuid.UUID,
        version: str,
        probabilite: float,
        niveau,
    ) -> ScoreRisqueRetard:
        """Conserve au plus un score par échéance et version (MLD §5.2)."""
        for ancien in self.db.scalars(
            select(ScoreRisqueRetard).where(
                ScoreRisqueRetard.echeance_id == echeance_id,
                ScoreRisqueRetard.version_modele == version,
            )
        ).all():
            self.db.delete(ancien)
        score = ScoreRisqueRetard(
            echeance_id=echeance_id,
            probabilite_retard=probabilite,
            niveau=niveau,
            version_modele=version,
        )
        self.db.add(score)
        self.db.flush()
        return score
