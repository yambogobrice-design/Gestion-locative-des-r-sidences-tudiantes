"""Échéances de loyer semestrielles et paiements (US04)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import TypePaiement

if TYPE_CHECKING:
    from app.models.demande import Attribution
    from app.models.score import ScoreRisqueRetard


class EcheanceLoyer(Base):
    """Montant semestriel exigible, figé à l'émission (MLD §5.2)."""

    __tablename__ = "echeance_loyer"
    __table_args__ = (
        UniqueConstraint(
            "attribution_id", "periode_concernee", name="uq_echeance_attribution_periode"
        ),
        CheckConstraint("montant_du >= 0", name="ck_echeance_montant"),
        Index("ix_echeance_date", "date_echeance"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attribution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attribution.id"), nullable=False
    )
    periode_concernee: Mapped[str] = mapped_column(String(12), nullable=False)
    date_echeance: Mapped[date] = mapped_column(Date, nullable=False)
    montant_du: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    attribution: Mapped["Attribution"] = relationship(back_populates="echeances")
    paiements: Mapped[list["Paiement"]] = relationship(back_populates="echeance")
    scores: Mapped[list["ScoreRisqueRetard"]] = relationship(back_populates="echeance")


class Paiement(Base):
    """Versement : LOYER rattaché à une échéance, CAUTION à une attribution."""

    __tablename__ = "paiement"
    __table_args__ = (
        CheckConstraint("type IN ('LOYER', 'CAUTION')", name="ck_paiement_type"),
        CheckConstraint("montant > 0", name="ck_paiement_montant"),
        Index("ix_paiement_echeance_date", "echeance_id", "date_versement"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    reference_paiement: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True
    )
    numero_recu: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    etudiant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("etudiant.utilisateur_id"), nullable=False
    )
    attribution_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("attribution.id"), nullable=True
    )
    echeance_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("echeance_loyer.id"), nullable=True
    )
    type: Mapped[TypePaiement] = mapped_column(
        SAEnum(TypePaiement, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    montant: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    periode_concernee: Mapped[str | None] = mapped_column(String(12), nullable=True)
    date_versement: Mapped[date] = mapped_column(Date, nullable=False)
    chemin_pdf: Mapped[str | None] = mapped_column(String(255), nullable=True)

    echeance: Mapped[EcheanceLoyer | None] = relationship(back_populates="paiements")
    attribution: Mapped["Attribution | None"] = relationship(back_populates="paiements")
