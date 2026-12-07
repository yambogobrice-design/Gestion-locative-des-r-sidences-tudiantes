"""Quitus de début de semestre (US06) décidé par le comptable (US12).

Distinct du quitus de fin d'occupation (models/document.py) : celui-ci atteste que
l'étudiant a réglé le semestre auprès de la comptabilité. Sa validation conditionne
le dépôt d'une demande de logement (US02).
"""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import StatutQuitusSemestriel
from app.models.referentiel import utcnow


class QuitusSemestriel(Base):
    __tablename__ = "quitus_semestriel"
    __table_args__ = (
        CheckConstraint("montant_declare > 0", name="ck_quitus_semestriel_montant"),
        # Au plus un quitus en attente ou validé par étudiant et semestre.
        Index(
            "uq_quitus_semestriel_actif",
            "etudiant_id",
            "semestre",
            unique=True,
            postgresql_where=text("statut IN ('EN_ATTENTE', 'VALIDE')"),
            sqlite_where=text("statut IN ('EN_ATTENTE', 'VALIDE')"),
        ),
        Index("ix_quitus_semestriel_statut", "statut"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    etudiant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("etudiant.utilisateur_id"), nullable=False
    )
    semestre: Mapped[str] = mapped_column(String(12), nullable=False)
    montant_declare: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    reference_versement: Mapped[str] = mapped_column(String(50), nullable=False)
    statut: Mapped[StatutQuitusSemestriel] = mapped_column(
        SAEnum(StatutQuitusSemestriel, native_enum=False, length=10, create_constraint=True),
        nullable=False,
        default=StatutQuitusSemestriel.EN_ATTENTE,
    )
    date_soumission: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    date_decision: Mapped[datetime | None] = mapped_column(nullable=True)
    decideur_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("utilisateur.id"), nullable=True
    )
    motif: Mapped[str | None] = mapped_column(String(500), nullable=True)
    paiement_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("paiement.id"), nullable=True
    )
    # Photo de la preuve de versement jointe par l'étudiant (reçu bancaire),
    # consultée par la comptabilité avant validation. Chemin relatif sous
    # DOCUMENTS_DIR ; jamais exposée à d'autres profils (ENF-02).
    preuve_paiement: Mapped[str | None] = mapped_column(String(255), nullable=True)
