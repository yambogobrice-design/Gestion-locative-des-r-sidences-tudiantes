"""Comptes utilisateurs et fiches étudiantes (ENF-01, ENF-02)."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum as SAEnum,
    ForeignKey,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import Role

if TYPE_CHECKING:
    from app.models.demande import DemandeLogement


class Utilisateur(Base):
    """Compte commun aux profils (spécialisé par Etudiant)."""

    __tablename__ = "utilisateur"
    __table_args__ = (
        CheckConstraint(
            "role IN ('ETUDIANT', 'GESTIONNAIRE_DSG', 'RESPONSABLE_DSG', "
            "'CONCIERGE', 'COMPTABLE')",
            name="ck_utilisateur_role",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    identifiant: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[Role] = mapped_column(
        SAEnum(Role, native_enum=False, length=20, create_constraint=True),
        nullable=False,
    )
    campus_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("campus.id"), nullable=True
    )
    actif: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    etudiant: Mapped["Etudiant | None"] = relationship(
        back_populates="utilisateur", uselist=False
    )


class Etudiant(Base):
    """Fiche étudiante, clé partagée avec le compte (spécialisation)."""

    __tablename__ = "etudiant"

    utilisateur_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("utilisateur.id"), primary_key=True
    )
    matricule: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    annee_academique: Mapped[str] = mapped_column(String(9), nullable=False)
    autorisation_acces_valide: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    utilisateur: Mapped[Utilisateur] = relationship(back_populates="etudiant")
    demandes: Mapped[list["DemandeLogement"]] = relationship(back_populates="etudiant")
