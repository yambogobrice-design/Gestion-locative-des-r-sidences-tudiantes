"""Quitus de fin d'occupation : clôture et libération de la place (US06)."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import Quitus, Utilisateur
from app.models.enums import ActionAudit, StatutChambre, StatutDemande, TypeEtatDesLieux
from app.repositories.attribution import AttributionRepository
from app.repositories.echeance import EcheanceRepository
from app.repositories.etat import EtatRepository
from app.repositories.paiement import PaiementRepository
from app.repositories.quitus import QuitusRepository
from app.services.audit_service import AuditService
from app.services.echeances import solde_echeance
from app.services.pdf_service import PdfService


class QuitusService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attributions = AttributionRepository(db)
        self.echeances = EcheanceRepository(db)
        self.etats = EtatRepository(db)
        self.paiements = PaiementRepository(db)
        self.quitus = QuitusRepository(db)
        self.audit = AuditService(db)

    def emettre(
        self, auteur: Utilisateur, attribution_id: uuid.UUID
    ) -> Quitus:
        """Émet le quitus après contrôle du solde et du constat de sortie.

        La clôture libère une seule place (L2 §4.1) et clôture la demande.
        """
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        if self.quitus.get_by_attribution(attribution_id) is not None:
            raise BusinessError(
                409, "QUITUS_EXISTANT", "Un quitus existe déjà pour cette attribution."
            )
        etat_sortie = self.etats.get_by_type(
            attribution_id, TypeEtatDesLieux.SORTIE
        )
        if etat_sortie is None:
            raise BusinessError(
                409,
                "ETAT_SORTIE_MANQUANT",
                "L'état des lieux de sortie n'a pas encore été enregistré.",
            )

        total_du = Decimal("0.00")
        for echeance in self.echeances.list_by_attribution(attribution_id):
            if echeance.date_echeance < date.today():
                total_du += solde_echeance(self.db, echeance)
        if total_du > 0:
            raise BusinessError(
                409,
                "IMPAYE",
                "L'étudiant présente un impayé : quitus refusé.",
                champs={"montant_du": f"{total_du:.2f}"},
            )

        caution_totale = self.paiements.total_caution(attribution_id)
        retenue = min(etat_sortie.retenue_caution, caution_totale)
        restitue = max(caution_totale - etat_sortie.retenue_caution, Decimal("0.00"))

        annee = datetime.now(timezone.utc).year
        seq = self.quitus.count_numero_annee(annee) + 1
        quitus = Quitus(
            attribution_id=attribution_id,
            numero_quitus=f"QUIT-{annee}-{seq:06d}",
            solde_apure=True,
            etat_sortie_valide=True,
            montant_retenu=retenue,
            montant_restitue=restitue,
        )
        self.db.add(quitus)
        self.db.flush()

        # Clôture : la chambre récupère une place, la demande est clôturée.
        chambre = attribution.chambre
        chambre.places_disponibles = min(
            chambre.places_disponibles + 1, chambre.capacite
        )
        chambre.statut = (
            StatutChambre.LIBRE
            if chambre.places_disponibles == chambre.capacite
            else StatutChambre.ATTRIBUEE
        )
        attribution.active = False
        attribution.demande.statut = StatutDemande.CLOTUREE

        pdf = PdfService().generer_quitus(quitus, attribution)
        quitus.chemin_pdf = str(pdf)
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "quitus", quitus.id,
            {
                "attribution_id": str(attribution_id),
                "montant_retenu": f"{retenue:.2f}",
                "montant_restitue": f"{restitue:.2f}",
            },
        )
        self.db.commit()
        return quitus

    def obtenir_pdf(self, auteur: Utilisateur, quitus_id: uuid.UUID) -> Path:
        quitus = self.quitus.get(quitus_id)
        if quitus is None:
            raise BusinessError(404, "QUITUS_INTROUVABLE", "Quitus inconnu.")
        chemin = quitus.chemin_pdf
        if not chemin or not Path(chemin).is_file():
            pdf = PdfService().generer_quitus(quitus, quitus.attribution)
            quitus.chemin_pdf = str(pdf)
            self.db.commit()
            chemin = str(pdf)
        self.audit.log(
            auteur.id, ActionAudit.CONSULTATION, "quitus", quitus.id,
            {"numero_quitus": quitus.numero_quitus},
        )
        self.db.commit()
        return Path(chemin)
