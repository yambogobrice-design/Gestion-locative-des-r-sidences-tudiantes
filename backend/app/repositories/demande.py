"""Demandes de logement : requêtes et filtres (US02, US03)."""

import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Attribution, Chambre, DemandeLogement, Etudiant, Utilisateur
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
        recherche: str | None = None,
        page: int = 1,
        taille: int = 20,
        avec_etudiant: bool = False,
    ) -> tuple[list[DemandeLogement], int]:
        """Page de demandes, les plus récentes d'abord.

        ``avec_etudiant`` charge l'étudiant et son compte en deux requêtes groupées
        (liste du gestionnaire) au lieu de deux requêtes par ligne (N+1).
        ``recherche`` filtre librement sur le nom, le prénom, le matricule ou la
        référence de dossier (insensible à la casse et aux accents courants).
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
        if recherche is not None and recherche.strip():
            terme = recherche.strip()
            conditions.append(
                or_(
                    DemandeLogement.reference_suivi.ilike(f"%{terme}%"),
                    Etudiant.matricule.ilike(f"%{terme}%"),
                    Utilisateur.nom.ilike(f"%{terme}%"),
                    Utilisateur.prenom.ilike(f"%{terme}%"),
                )
            )

        base = select(func.count()).select_from(DemandeLogement)
        if recherche is not None and recherche.strip():
            base = (
                base.join(Etudiant, DemandeLogement.etudiant_id == Etudiant.utilisateur_id)
                .join(Utilisateur, Etudiant.utilisateur_id == Utilisateur.id)
            )
        total = self.db.scalar(base.where(*conditions)) or 0

        # Chambre attribuée affichée sur chaque ligne : chargée par requêtes groupées.
        requete = select(DemandeLogement).options(
            selectinload(DemandeLogement.attribution)
            .selectinload(Attribution.chambre)
            .selectinload(Chambre.batiment)
        )
        if recherche is not None and recherche.strip():
            requete = requete.join(
                Etudiant, DemandeLogement.etudiant_id == Etudiant.utilisateur_id
            ).join(Utilisateur, Etudiant.utilisateur_id == Utilisateur.id)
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
