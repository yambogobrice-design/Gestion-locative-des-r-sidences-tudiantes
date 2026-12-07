"""Quitus de fin d'occupation (US06) et attestations « à jour » (US12)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.demande import Attribution


class Quitus(Base):
    """Quitus émis après contrôle du solde et du constat de sortie (US06)."""

    __tablename__ = "quitus"
    __table_args__ = (
        UniqueConstraint("attribution_id", name="uq_quitus_attribution"),
        CheckConstraint("montant_restitue >= 0", name="ck_quitus_restitue"),
        CheckConstraint("montant_retenu >= 0", name="ck_quitus_retenu"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attribution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attribution.id"), nullable=False
    )
    numero_quitus: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    date_emission: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    solde_apure: Mapped[bool] = mapped_column(Boolean, nullable=False)
    etat_sortie_valide: Mapped[bool] = mapped_column(Boolean, nullable=False)
    montant_restitue: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=0
    )
    montant_retenu: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=0
    )
    chemin_pdf: Mapped[str | None] = mapped_column(String(255), nullable=True)

    attribution: Mapped["Attribution"] = relationship(back_populates="quitus")


class AttestationAJour(Base):
    """Attestation « à jour » délivrée pour la réinscription (US12)."""

    __tablename__ = "attestation_a_jour"
    __table_args__ = (
        # Une seule attestation valide par étudiant et année (MLD §5.2).
        Index(
            "uq_attestation_valide_etudiant_annee",
            "etudiant_id",
            "annee_concernee",
            unique=True,
            postgresql_where=text("est_valide"),
            sqlite_where=text("est_valide"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    etudiant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("etudiant.utilisateur_id"), nullable=False
    )
    numero_attestation: Mapped[str] = mapped_column(
        String(30), nullable=False, unique=True
    )
    annee_concernee: Mapped[str] = mapped_column(String(9), nullable=False)
    date_delivrance: Mapped[date] = mapped_column(Date, nullable=False)
    est_valide: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
