"""Attribution transactionnelle d'une chambre libre (US03)."""

import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import Attribution, Chambre, DemandeLogement, EcheanceLoyer, Utilisateur
from app.models.enums import ActionAudit, GenreBatiment, Role, StatutChambre, StatutDemande
from app.repositories.attribution import AttributionRepository
from app.repositories.demande import DemandeRepository
from app.services.audit_service import AuditService
from app.services.echeances import montant_semestriel, periodes_pour


class AttributionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attributions = AttributionRepository(db)
        self.demandes = DemandeRepository(db)
        self.audit = AuditService(db)

    def attribuer(
        self,
        auteur: Utilisateur,
        demande_id: uuid.UUID,
        chambre_id: uuid.UUID,
        *,
        derogation_mixite: bool = False,
        derogation_type: bool = False,
        date_sortie_prevue: date | None = None,
        autorise_par: str | None = None,
    ) -> tuple[Attribution, DemandeLogement, Chambre]:
        """Attribue une chambre libre à une demande validée (US03).

        Le gestionnaire peut, en cas de manque de places, déroger au bâtiment
        habituel (mixité) ou au type souhaité ; une occupation exceptionnelle
        porte une date de sortie et le nom de la personne qui l'autorise. Ces
        choix sont journalisés.

        La réservation de la place est transactionnelle : la chambre est
        verrouillée (FOR UPDATE sur PostgreSQL) et toutes les écritures
        (attribution, décrément des places, échéances semestrielles,
        changement de statut) sont appliquées dans la même transaction.
        """
        demande = self.demandes.get(demande_id)
        if demande is None:
            raise BusinessError(404, "DEMANDE_INTROUVABLE", "Demande inconnue.")
        if self.attributions.get_by_demande(demande_id) is not None:
            raise BusinessError(
                409,
                "ATTRIBUTION_EXISTANTE",
                "Cette demande a déjà fait l'objet d'une attribution.",
            )
        if demande.statut != StatutDemande.VALIDEE:
            raise BusinessError(
                409,
                "DEMANDE_NON_VALIDEE",
                "Seule une demande validée peut être attribuée.",
            )
        chambre = self.db.execute(
            select(Chambre).where(Chambre.id == chambre_id).with_for_update()
        ).scalar_one_or_none()
        if chambre is None:
            raise BusinessError(404, "CHAMBRE_INTROUVABLE", "Chambre inconnue.")
        if chambre.batiment.campus_id != demande.campus_id:
            raise BusinessError(
                409,
                "CHAMBRE_INCOMPATIBLE",
                "La chambre n'est pas située sur le campus demandé.",
            )
        if date_sortie_prevue is not None and not (autorise_par or "").strip():
            raise BusinessError(
                422,
                "AUTORISATION_REQUISE",
                "Une occupation exceptionnelle doit indiquer qui l'autorise.",
            )
        if chambre.type_chambre != demande.type_chambre_souhaite and not derogation_type:
            raise BusinessError(
                409,
                "CHAMBRE_INCOMPATIBLE",
                "Le type de la chambre ne correspond pas à la demande.",
            )
        if chambre.en_maintenance:
            raise BusinessError(
                409, "CHAMBRE_EN_MAINTENANCE", "Cette chambre est en maintenance."
            )
        if chambre.places_disponibles <= 0:
            raise BusinessError(
                409, "CHAMBRE_COMPLETE", "Cette chambre n'a plus de place libre."
            )
        if not derogation_mixite:
            self._verifier_batiment(demande, chambre)

        chambre.places_disponibles -= 1
        chambre.statut = StatutChambre.ATTRIBUEE
        attribution = Attribution(
            demande_id=demande.id,
            chambre_id=chambre.id,
            date_sortie_prevue=date_sortie_prevue,
        )
        demande.statut = StatutDemande.ATTRIBUEE
        self.db.add(attribution)
        try:
            self.db.flush()
            # Échéances semestrielles créées à l'attribution (paramètres démo).
            for periode, date_echeance in periodes_pour(demande.annee_universitaire):
                self.db.add(
                    EcheanceLoyer(
                        attribution_id=attribution.id,
                        periode_concernee=periode,
                        date_echeance=date_echeance,
                        montant_du=montant_semestriel(chambre.loyer_mensuel),
                    )
                )
            details = {"demande_id": str(demande.id), "chambre_id": str(chambre.id)}
            if derogation_mixite:
                details["derogation_mixite"] = True
            if derogation_type:
                details["derogation_type"] = True
            if date_sortie_prevue is not None:
                details["date_sortie_prevue"] = date_sortie_prevue.isoformat()
                details["autorise_par"] = (autorise_par or "").strip()
            self.audit.log(
                auteur.id, ActionAudit.CREATION, "attribution", attribution.id, details
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessError(
                409,
                "CHAMBRE_COMPLETE",
                "La chambre vient d'être complétée par une autre attribution.",
            ) from exc
        return attribution, demande, chambre

    @staticmethod
    def _verifier_batiment(demande: DemandeLogement, chambre: Chambre) -> None:
        """Bâtiments garçons ou filles : refus si le sexe de l'étudiant ne correspond pas
        et que la mixité n'est pas autorisée pour ce bâtiment."""
        sexe = demande.etudiant.sexe
        batiment = chambre.batiment
        if sexe is None or batiment.mixite_autorisee:
            return
        attendu = "F" if batiment.genre_habituel == GenreBatiment.FEMININ else "M"
        if sexe != attendu:
            raise BusinessError(
                409,
                "BATIMENT_INCOMPATIBLE",
                f"Le bâtiment {batiment.code} n'accueille pas ce profil.",
            )

    def lister(
        self,
        user: Utilisateur,
        campus_id: uuid.UUID | None,
        actives: bool | None,
        chambre_id: uuid.UUID | None,
        page: int,
        taille: int,
    ):
        # Le concierge ne voit que les attributions de son campus (ENF-02).
        if user.role == Role.CONCIERGE:
            if user.campus_id is None:
                raise BusinessError(
                    403,
                    "ACCES_REFUSE",
                    "Aucun campus ne vous est affecté : accès impossible.",
                )
            campus_id = user.campus_id
        return self.attributions.list(campus_id, actives, chambre_id, page, taille)
