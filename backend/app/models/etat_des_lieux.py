"""États des lieux d'entrée et de sortie (US09)."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    Numeric,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import TypeEtatDesLieux
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.demande import Attribution


class EtatDesLieux(Base):
    """Constat daté du concierge, au plus un par type et par attribution."""

    __tablename__ = "etat_des_lieux"
    __table_args__ = (
        UniqueConstraint("attribution_id", "type", name="uq_etat_attribution_type"),
        CheckConstraint("type IN ('ENTREE', 'SORTIE')", name="ck_etat_type"),
        CheckConstraint("retenue_caution >= 0", name="ck_etat_retenue"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attribution_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("attribution.id"), nullable=False
    )
    type: Mapped[TypeEtatDesLieux] = mapped_column(
        SAEnum(TypeEtatDesLieux, native_enum=False, length=6, create_constraint=True),
        nullable=False,
    )
    date_constat: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    retenue_caution: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=0
    )

    attribution: Mapped["Attribution"] = relationship(back_populates="etats_des_lieux")
