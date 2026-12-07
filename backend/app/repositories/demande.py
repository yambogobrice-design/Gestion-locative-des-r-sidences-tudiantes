"""Demandes de logement : requêtes et filtres (US02, US03)."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attribution, Chambre, DemandeLogement, Etudiant
from app.models.enums import StatutDemande


class DemandeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, demande_id: uuid.UUID) -> DemandeLogement | None:
        return self.db.get(DemandeLogement, demande_id)

    def get_active_by_etudiant_annee(
        self, etudiant_id: uuid.UUID, annee_universitaire: str
    ) -> DemandeLogement | None:
        return self.db.scalars(
            select(DemandeLogement).where(
                DemandeLogement.etudiant_id == etudiant_id,
                DemandeLogement.annee_universitaire == annee_universitaire,
                DemandeLogement.statut.in_(
                    [
                        StatutDemande.EN_ATTENTE,
                        StatutDemande.VALIDEE,
                        StatutDemande.ATTRIBUEE,
                    ]
                ),
            )
        ).first()

    def list(
        self,
        etudiant_id: uuid.UUID | None = None,
        campus_id: uuid.UUID | None = None,
        statut: StatutDemande | None = None,
        annee_universitaire: str | None = None,
        page: int = 1,
        taille: int = 20,
        avec_etudiant: bool = False,
    ) -> tuple[list[DemandeLogement], int]:
        """Page de demandes, les plus récentes d'abord.

        ``avec_etudiant`` charge l'étudiant et son compte en deux requêtes groupées
        (liste du gestionnaire) au lieu de deux requêtes par ligne (N+1).
        """
        conditions = []
        if etudiant_id is not None:
            conditions.append(DemandeLogement.etudiant_id == etudiant_id)
        if campus_id is not None:
            conditions.append(DemandeLogement.campus_id == campus_id)
        if statut is not None:
            conditions.append(DemandeLogement.statut == statut)
        if annee_universitaire is not None:
            conditions.append(DemandeLogement.annee_universitaire == annee_universitaire)

        total = (
            self.db.scalar(
                select(func.count()).select_from(DemandeLogement).where(*conditions)
            )
            or 0
        )
        # Chambre attribuée affichée sur chaque ligne : chargée par requêtes groupées.
        requete = select(DemandeLogement).options(
            selectinload(DemandeLogement.attribution)
            .selectinload(Attribution.chambre)
            .selectinload(Chambre.batiment)
        )
        if avec_etudiant:
            requete = requete.options(
                selectinload(DemandeLogement.etudiant).selectinload(Etudiant.utilisateur)
            )
        rows = self.db.scalars(
            requete
            .where(*conditions)
            .order_by(DemandeLogement.date_depot.desc())
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total

    def count_prefixe_reference(self, prefixe: str) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(DemandeLogement)
                .where(DemandeLogement.reference_suivi.like(f"{prefixe}%"))
            )
            or 0
        )
