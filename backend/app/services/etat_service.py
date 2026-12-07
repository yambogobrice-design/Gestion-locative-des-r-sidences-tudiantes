"""États des lieux d'entrée et de sortie (US09)."""

import uuid
from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import EtatDesLieux, Utilisateur
from app.models.enums import ActionAudit, Role, StatutChambre, TypeEtatDesLieux
from app.repositories.attribution import AttributionRepository
from app.repositories.etat import EtatRepository
from app.repositories.paiement import PaiementRepository
from app.schemas.etat import EtatCreate
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService


class EtatService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attributions = AttributionRepository(db)
        self.etats = EtatRepository(db)
        self.paiements = PaiementRepository(db)
        self.audit = AuditService(db)
        self.notifications = NotificationService(db)

    def _verifier_perimetre(self, auteur: Utilisateur, attribution) -> None:
        """Le concierge n'agit que sur les attributions de son campus."""
        if auteur.role == Role.CONCIERGE:
            if auteur.campus_id is None:
                raise BusinessError(
                    403,
                    "ACCES_REFUSE",
                    "Aucun campus ne vous est affecté : accès impossible.",
                )
            if attribution.chambre.batiment.campus_id != auteur.campus_id:
                raise BusinessError(
                    403,
                    "ACCES_REFUSE",
                    "Cette attribution ne relève pas de votre campus.",
                )

    def creer(
        self, auteur: Utilisateur, attribution_id: uuid.UUID, data: EtatCreate
    ) -> EtatDesLieux:
        """Saisit un constat ; au plus un par type et par attribution (US09).

        Le constat de sortie est saisi au retour des clés : il libère la place
        dans la même transaction (L2 V5, SEQ-2). Le dossier financier reste
        ouvert jusqu'au quitus (impayés, retenue sur caution).
        """
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        self._verifier_perimetre(auteur, attribution)
        if self.etats.get_by_type(attribution_id, data.type) is not None:
            raise BusinessError(
                409,
                "ETAT_DES_LIEUX_EXISTANT",
                "Un état des lieux de ce type existe déjà pour cette attribution.",
            )
        if data.type == TypeEtatDesLieux.ENTREE and data.retenue_caution > 0:
            raise BusinessError(
                422,
                "RETENUE_INVALIDE",
                "Une retenue n'est possible que sur un état des lieux de sortie.",
            )
        if data.type == TypeEtatDesLieux.SORTIE:
            caution_totale = self.paiements.total_caution(attribution_id)
            if data.retenue_caution > caution_totale:
                raise BusinessError(
                    422,
                    "RETENUE_DEPASSE_CAUTION",
                    "La retenue dépasse la caution versée.",
                    champs={"caution_versee": f"{caution_totale:.2f}"},
                )
        etat = EtatDesLieux(
            attribution_id=attribution_id,
            type=data.type,
            date_constat=data.date_constat,
            observations=data.observations,
            retenue_caution=Decimal(data.retenue_caution),
        )
        self.db.add(etat)
        self.db.flush()
        details = {"attribution_id": str(attribution_id), "type": data.type.value}
        if data.type == TypeEtatDesLieux.ENTREE:
            attribution.cles_remises = True
            attribution.date_entree_effective = data.date_constat.date()
            # Le tableau de bord de la DSG est notifié de la remise des clés.
            self.notifications.notifier_roles(
                [Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG],
                f"Clés remises à {attribution.demande.etudiant.utilisateur.prenom} "
                f"{attribution.demande.etudiant.utilisateur.nom} pour la chambre "
                f"{attribution.chambre.batiment.code}-{attribution.chambre.numero}.",
                type_="CLES",
                entite_id=attribution.id,
            )
        if data.type == TypeEtatDesLieux.SORTIE:
            self._liberer_place(attribution.chambre)
            details["place_liberee"] = True
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "etat_des_lieux", etat.id, details
        )
        self.db.commit()
        return etat

    @staticmethod
    def _liberer_place(chambre) -> None:
        """Rend une place à la chambre, sans dépasser sa capacité."""
        chambre.places_disponibles = min(
            chambre.places_disponibles + 1, chambre.capacite
        )
        chambre.statut = (
            StatutChambre.LIBRE
            if chambre.places_disponibles == chambre.capacite
            else StatutChambre.ATTRIBUEE
        )

    def lister(
        self,
        auteur: Utilisateur,
        attribution_id: uuid.UUID,
        type_etat: TypeEtatDesLieux | None,
    ) -> list[EtatDesLieux]:
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        self._verifier_perimetre(auteur, attribution)
        return self.etats.list_by_attribution(attribution_id, type_etat)
