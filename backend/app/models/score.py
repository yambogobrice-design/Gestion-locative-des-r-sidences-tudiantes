"""Score indicatif de risque de retard (US13, composant IA)."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    Float,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import NiveauRisque
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.paiement import EcheanceLoyer


class ScoreRisqueRetard(Base):
    """Score versionné : au plus un par échéance et version du modèle."""

    __tablename__ = "score_risque_retard"
    __table_args__ = (
        UniqueConstraint("echeance_id", "version_modele", name="uq_score_echeance_version"),
        CheckConstraint(
            "probabilite_retard BETWEEN 0 AND 1", name="ck_score_proba"
        ),
        CheckConstraint(
            "niveau IN ('FAIBLE', 'MODERE', 'ELEVE')", name="ck_score_niveau"
        ),
        Index("ix_score_echeance_version", "echeance_id", "version_modele"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    echeance_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("echeance_loyer.id"), nullable=False
    )
    probabilite_retard: Mapped[float] = mapped_column(Float, nullable=False)
    niveau: Mapped[NiveauRisque] = mapped_column(
        SAEnum(NiveauRisque, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    version_modele: Mapped[str] = mapped_column(String(20), nullable=False)
    date_calcul: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)

    echeance: Mapped["EcheanceLoyer"] = relationship(back_populates="scores")
