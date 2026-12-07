"""Référentiel : campus, bâtiments et chambres (US01)."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import GenreBatiment, StatutChambre, TypeChambre

if TYPE_CHECKING:
    from app.models.demande import Attribution


def utcnow() -> datetime:
    """Horodatage courant en UTC, sans fuseau (convention MLD §5.2)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Campus(Base):
    """Campus de l'établissement (pilote : Ouagadougou)."""

    __tablename__ = "campus"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    nom: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    localisation: Mapped[str] = mapped_column(String(255), nullable=False)

    batiments: Mapped[list["Batiment"]] = relationship(back_populates="campus")


class Batiment(Base):
    """Bâtiment d'un campus (B2 à B5 garçons, B10 à B11 filles)."""

    __tablename__ = "batiment"
    __table_args__ = (
        UniqueConstraint("campus_id", "code", name="uq_batiment_campus_code"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    campus_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("campus.id"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    genre_habituel: Mapped[GenreBatiment] = mapped_column(
        SAEnum(GenreBatiment, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    mixite_autorisee: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    campus: Mapped[Campus] = relationship(back_populates="batiments")
    chambres: Mapped[list["Chambre"]] = relationship(back_populates="batiment")


class Chambre(Base):
    """Chambre d'un bâtiment : capacité 1 (simple) ou 2 (double)."""

    __tablename__ = "chambre"
    __table_args__ = (
        UniqueConstraint("batiment_id", "numero", name="uq_chambre_batiment_numero"),
        CheckConstraint("capacite BETWEEN 1 AND 2", name="ck_chambre_capacite"),
        CheckConstraint(
            "places_disponibles >= 0 AND places_disponibles <= capacite",
            name="ck_chambre_places",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    batiment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("batiment.id"), nullable=False
    )
    numero: Mapped[str] = mapped_column(String(10), nullable=False)
    type_chambre: Mapped[TypeChambre] = mapped_column(
        SAEnum(TypeChambre, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    capacite: Mapped[int] = mapped_column(Integer, nullable=False)
    places_disponibles: Mapped[int] = mapped_column(Integer, nullable=False)
    loyer_mensuel: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    statut: Mapped[StatutChambre] = mapped_column(
        SAEnum(StatutChambre, native_enum=False, length=10, create_constraint=True),
        nullable=False,
        default=StatutChambre.LIBRE,
    )
    # Chambre retirée de l'attribution le temps des travaux (écran Chambres DSG).
    en_maintenance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    batiment: Mapped[Batiment] = relationship(back_populates="chambres")
    attributions: Mapped[list["Attribution"]] = relationship(back_populates="chambre")

    @property
    def batiment_code(self) -> str:
        return self.batiment.code

    @property
    def occupants(self) -> list[uuid.UUID]:
        """Étudiants logés : attribution active dont la sortie n'est pas constatée."""
        return [
            a.demande.etudiant_id
            for a in self.attributions
            if a.active and not a.sortie_constatee
        ]
