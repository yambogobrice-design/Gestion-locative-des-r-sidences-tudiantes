"""Passeport intelligent de chambre (US13) : analyse des photos d'entrée et de sortie.

Le résultat du module ia/passeport_chambre (constats, zones, proposition de retenue,
historique des corrections) est conservé tel quel en JSON. Les photos ne sont pas
stockées : seules les mesures et décisions sont gardées (ENF-02).
"""

import uuid
from datetime import datetime

from sqlalchemy import Enum as SAEnum, ForeignKey, Index, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import StatutAnalyseVisuelle
from app.models.referentiel import utcnow


class AnalyseVisuelle(Base):
    __tablename__ = "analyse_visuelle"
    __table_args__ = (Index("ix_analyse_visuelle_attribution", "attribution_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attribution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attribution.id"), nullable=False
    )
    statut: Mapped[StatutAnalyseVisuelle] = mapped_column(
        SAEnum(StatutAnalyseVisuelle, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    resultat_json: Mapped[str] = mapped_column(Text, nullable=False)
    auteur_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("utilisateur.id"), nullable=False)
    date_creation: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    date_maj: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
