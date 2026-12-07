"""Journal d'audit : traçabilité des actions (ENF-06)."""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ActionAudit
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.utilisateur import Utilisateur


class JournalAudit(Base):
    """Trace horodatée de chaque création, modification, validation et
    consultation. Jamais modifiée ni supprimée par l'application."""

    __tablename__ = "journal_audit"
    __table_args__ = (
        CheckConstraint(
            "action IN ('CREATION', 'MODIFICATION', 'VALIDATION', 'SUPPRESSION', "
            "'CONSULTATION')",
            name="ck_audit_action",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    entite: Mapped[str] = mapped_column(String(50), nullable=False)
    entite_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action: Mapped[ActionAudit] = mapped_column(
        SAEnum(ActionAudit, native_enum=False, length=20, create_constraint=True),
        nullable=False,
    )
    auteur_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("utilisateur.id"), nullable=False
    )
    date_action: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)

    auteur: Mapped["Utilisateur"] = relationship()
