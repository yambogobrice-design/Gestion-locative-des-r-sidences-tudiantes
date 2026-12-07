"""Demandes de logement : dépôt, suivi et décision (US02, US03)."""

import uuid
from typing import Literal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import DemandeLogement, Etudiant, Utilisateur
from app.models.enums import ActionAudit, StatutDemande
from app.repositories.campus import CampusRepository
from app.repositories.demande import DemandeRepository
from app.schemas.demande import DemandeCreate
from app.services.audit_service import AuditService


class DemandeService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.demandes = DemandeRepository(db)
        self.campus = CampusRepository(db)
        self.audit = AuditService(db)

    def deposer(
        self, etudiant_user: Utilisateur, data: DemandeCreate
    ) -> DemandeLogement:
        """Dépose une demande ; une seule demande active par année (US02)."""
        etudiant = self.db.get(Etudiant, etudiant_user.id)
        if etudiant is None or not etudiant.autorisation_acces_valide:
            raise BusinessError(
                403,
                "ACCES_LOGEMENT_NON_AUTORISE",
                "Votre autorisation d'accès au service de logement n'est pas valide.",
            )
        if self.campus.get(data.campus_id) is None:
            raise BusinessError(404, "CAMPUS_INTROUVABLE", "Campus inconnu.")
        if (
            self.demandes.get_active_by_etudiant_annee(
                etudiant_user.id, data.annee_universitaire
            )
            is not None
        ):
            raise BusinessError(
                409,
                "DEMANDE_ACTIVE",
                "Vous avez déjà une demande active pour cette année.",
                champs={"annee_universitaire": data.annee_universitaire},
            )
        seq = (
            self.demandes.count_prefixe_reference(f"DEM-{data.annee_universitaire[:4]}-")
            + 1
        )
        demande = DemandeLogement(
            reference_suivi=f"DEM-{data.annee_universitaire[:4]}-{seq:06d}",
            etudiant_id=etudiant_user.id,
            campus_id=data.campus_id,
            annee_universitaire=data.annee_universitaire,
            type_chambre_souhaite=data.type_chambre_souhaite,
            renouvellement=data.renouvellement,
            avec_caution=data.avec_caution,
            statut=StatutDemande.EN_ATTENTE,
        )
        self.db.add(demande)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessError(
                409,
                "DEMANDE_ACTIVE",
                "Vous avez déjà une demande active pour cette année.",
            ) from exc
        self.audit.log(
            etudiant_user.id, ActionAudit.CREATION, "demande_logement", demande.id,
            {"reference_suivi": demande.reference_suivi},
        )
        self.db.commit()
        return demande

    def lister_miennes(
        self,
        etudiant_id: uuid.UUID,
        annee_universitaire: str | None,
        page: int,
        taille: int,
    ):
        return self.demandes.list(
            etudiant_id=etudiant_id,
            annee_universitaire=annee_universitaire,
            page=page,
            taille=taille,
        )

    def lister(
        self,
        campus_id: uuid.UUID | None,
        statut: StatutDemande | None,
        annee_universitaire: str | None,
        page: int,
        taille: int,
    ):
        return self.demandes.list(
            campus_id=campus_id,
            statut=statut,
            annee_universitaire=annee_universitaire,
            page=page,
            taille=taille,
            avec_etudiant=True,  # la réponse affiche nom, prénom et matricule
        )

    def changer_statut(
        self,
        auteur: Utilisateur,
        demande_id: uuid.UUID,
        statut: Literal["VALIDEE", "REJETEE"],
        motif: str | None,
    ) -> DemandeLogement:
        """Décision du gestionnaire sur une demande en attente (US03)."""
        demande = self.demandes.get(demande_id)
        if demande is None:
            raise BusinessError(404, "DEMANDE_INTROUVABLE", "Demande inconnue.")
        if demande.statut != StatutDemande.EN_ATTENTE:
            raise BusinessError(
                409,
                "TRANSITION_INVALIDE",
                "Cette demande n'est plus en attente : décision impossible.",
            )
        if statut == "REJETEE" and not motif:
            raise BusinessError(
                422, "MOTIF_REQUIS", "Un motif est requis en cas de rejet."
            )
        nouveau = (
            StatutDemande.VALIDEE if statut == "VALIDEE" else StatutDemande.REJETEE
        )
        demande.statut = nouveau
        self.audit.log(
            auteur.id,
            ActionAudit.VALIDATION,
            "demande_logement",
            demande.id,
            {"statut": nouveau.value, "motif": motif},
        )
        self.db.commit()
        return demande
