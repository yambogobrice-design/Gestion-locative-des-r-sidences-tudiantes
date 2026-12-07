"""Notifications internes : événements du parcours signalés aux profils concernés.

Le tableau de bord du DSG est prévenu quand une étape du parcours est franchie
(clés remises, dossier reçu par le concierge, paiement validé, demande déposée
ou annulée). Chaque notification est rattachée à un destinataire et reste
consultable jusqu'à sa lecture.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.utilisateur import Utilisateur


class Notification(Base):
    __tablename__ = "notification"
    __table_args__ = (
        Index("ix_notification_destinataire_lu", "destinataire_id", "lu"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    destinataire_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("utilisateur.id"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(30), nullable=False, default="INFO")
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    # Entité métier concernée (demande, attribution, quitus…) : utile pour un lien futur.
    entite_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    lu: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    cree_le: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)

    destinataire: Mapped["Utilisateur"] = relationship()
