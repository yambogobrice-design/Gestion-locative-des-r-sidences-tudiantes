"""Demandes de logement et attributions de chambres (US02, US03)."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Enum as SAEnum,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import StatutDemande, TypeChambre, TypeEtatDesLieux
from app.models.referentiel import utcnow

if TYPE_CHECKING:
    from app.models.document import Quitus
    from app.models.etat_des_lieux import EtatDesLieux
    from app.models.paiement import EcheanceLoyer, Paiement
    from app.models.referentiel import Campus, Chambre
    from app.models.utilisateur import Etudiant

STATUTS_ACTIFS_SQL = (
    "statut IN ('EN_ATTENTE', 'EN_INSTRUCTION', 'LISTE_ATTENTE', 'VALIDEE', 'ATTRIBUEE')"
)


class DemandeLogement(Base):
    """Demande de logement déposée par un étudiant (US02)."""

    __tablename__ = "demande_logement"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('EN_ATTENTE', 'EN_INSTRUCTION', 'LISTE_ATTENTE', 'VALIDEE', "
            "'ATTRIBUEE', 'REJETEE', 'ANNULEE', 'CLOTUREE')",
            name="ck_demande_statut",
        ),
        # Une seule demande active par étudiant et année universitaire (MLD §5.2).
        Index(
            "uq_demande_active_etudiant_annee",
            "etudiant_id",
            "annee_universitaire",
            unique=True,
            postgresql_where=text(STATUTS_ACTIFS_SQL),
            sqlite_where=text(STATUTS_ACTIFS_SQL),
        ),
        Index("ix_demande_campus_statut", "campus_id", "statut"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    reference_suivi: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    etudiant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("etudiant.utilisateur_id"), nullable=False
    )
    campus_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("campus.id"), nullable=False)
    annee_universitaire: Mapped[str] = mapped_column(String(9), nullable=False)
    type_chambre_souhaite: Mapped[TypeChambre] = mapped_column(
        SAEnum(TypeChambre, native_enum=False, length=10, create_constraint=True),
        nullable=False,
    )
    renouvellement: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    avec_caution: Mapped[bool] = mapped_column(Boolean, nullable=False)
    statut: Mapped[StatutDemande] = mapped_column(
        SAEnum(StatutDemande, native_enum=False, length=16, create_constraint=True),
        nullable=False,
        default=StatutDemande.EN_ATTENTE,
    )
    date_depot: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    # Dernière décision du gestionnaire (rejet, liste d'attente) affichée à l'étudiant.
    motif: Mapped[str | None] = mapped_column(String(500), nullable=True)
    date_decision: Mapped[datetime | None] = mapped_column(nullable=True)

    etudiant: Mapped["Etudiant"] = relationship(back_populates="demandes")
    campus: Mapped["Campus"] = relationship()
    attribution: Mapped["Attribution | None"] = relationship(
        back_populates="demande", uselist=False
    )

    @property
    def attribution_id(self) -> uuid.UUID | None:
        return self.attribution.id if self.attribution else None

    @property
    def chambre_id(self) -> uuid.UUID | None:
        return self.attribution.chambre_id if self.attribution else None

    @property
    def chambre_libelle(self) -> str | None:
        if self.attribution is None:
            return None
        chambre = self.attribution.chambre
        return f"{chambre.batiment.code}-{chambre.numero}"

    @property
    def cles_remises(self) -> bool:
        return bool(self.attribution and self.attribution.cles_remises)


class Attribution(Base):
    """Attribution d'une chambre à une demande validée (US03)."""

    __tablename__ = "attribution"
    __table_args__ = (
        # Une demande produit au plus une attribution.
        UniqueConstraint("demande_id", name="uq_attribution_demande"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    demande_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("demande_logement.id"), nullable=False
    )
    chambre_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("chambre.id"), nullable=False)
    date_attribution: Mapped[datetime] = mapped_column(nullable=False, default=utcnow)
    date_entree_effective: Mapped[date | None] = mapped_column(Date, nullable=True)
    date_sortie_prevue: Mapped[date | None] = mapped_column(Date, nullable=True)
    cles_remises: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Vrai quand le concierge a réceptionné et validé le dossier (avant l'état
    # des lieux d'entrée et la remise des clés). La DSG en est notifiée.
    dossier_valide: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    demande: Mapped[DemandeLogement] = relationship(back_populates="attribution")
    chambre: Mapped["Chambre"] = relationship(back_populates="attributions")
    etats_des_lieux: Mapped[list["EtatDesLieux"]] = relationship(
        back_populates="attribution"
    )
    echeances: Mapped[list["EcheanceLoyer"]] = relationship(back_populates="attribution")
    paiements: Mapped[list["Paiement"]] = relationship(back_populates="attribution")
    quitus: Mapped["Quitus | None"] = relationship(
        back_populates="attribution", uselist=False
    )

    @property
    def sortie_constatee(self) -> bool:
        return any(e.type == TypeEtatDesLieux.SORTIE for e in self.etats_des_lieux)
