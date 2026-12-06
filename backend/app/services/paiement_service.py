"""Enregistrement des paiements et édition des reçus (US04)."""

import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import BusinessError
from app.models import Attribution, Etudiant, Paiement, Utilisateur
from app.models.enums import ActionAudit, TypePaiement
from app.repositories.attribution import AttributionRepository
from app.repositories.echeance import EcheanceRepository
from app.repositories.paiement import PaiementRepository
from app.schemas.paiement import PaiementCreate
from app.services.audit_service import AuditService
from app.services.echeances import solde_echeance
from app.services.pdf_service import PdfService


class PaiementService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.paiements = PaiementRepository(db)
        self.attributions = AttributionRepository(db)
        self.echeances = EcheanceRepository(db)
        self.audit = AuditService(db)

    def enregistrer(
        self, auteur: Utilisateur, data: PaiementCreate
    ) -> tuple[Paiement, Decimal]:
        """Enregistre un versement et génère le reçu numéroté (US04).

        Une référence bancaire déjà saisie n'entraîne aucun second
        encaissement (risque R04 du L1).
        """
        if self.paiements.get_by_reference(data.reference_paiement) is not None:
            raise BusinessError(
                409,
                "REFERENCE_PAIEMENT_DEJA_UTILISEE",
                "Cette référence de paiement a déjà été saisie.",
                champs={"reference_paiement": data.reference_paiement},
            )
        etudiant = self.db.get(Etudiant, data.etudiant_id)
        if etudiant is None:
            raise BusinessError(404, "ETUDIANT_INTROUVABLE", "Étudiant inconnu.")
        if data.montant <= 0:
            raise BusinessError(
                422, "MONTANT_INCOHERENT", "Le montant doit être strictement positif."
            )

        attribution, echeance, solde = self._resoudre(data)

        seq = self.paiements.count_numero_annee(data.date_versement.year) + 1
        numero = f"RECU-{data.date_versement.year}-{seq:06d}"
        paiement = Paiement(
            reference_paiement=data.reference_paiement,
            numero_recu=numero,
            etudiant_id=data.etudiant_id,
            attribution_id=attribution.id if attribution else None,
            echeance_id=echeance.id if echeance else None,
            type=data.type,
            montant=data.montant,
            periode_concernee=data.periode_concernee,
            date_versement=data.date_versement,
        )
        self.db.add(paiement)
        self.db.flush()
        pdf = PdfService().generer_recu(paiement, etudiant.utilisateur)
        paiement.chemin_pdf = str(pdf)
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "paiement", paiement.id,
            {"numero_recu": numero, "type": data.type.value},
        )
        self.db.commit()
        return paiement, solde

    def _resoudre(self, data: PaiementCreate):
        """Résout l'attribution et l'échéance cibles du versement."""
        if data.type == TypePaiement.LOYER:
            if data.attribution_id is not None:
                attribution = self.attributions.get(data.attribution_id)
                if attribution is None:
                    raise BusinessError(
                        422, "ATTRIBUTION_INCOHERENTE", "Attribution inconnue."
                    )
                if attribution.demande.etudiant_id != data.etudiant_id:
                    raise BusinessError(
                        422,
                        "ATTRIBUTION_INCOHERENTE",
                        "Cette attribution n'appartient pas à l'étudiant indiqué.",
                    )
                echeance = self.echeances.get_by_attribution_periode(
                    attribution.id, data.periode_concernee
                )
                if echeance is None:
                    raise BusinessError(
                        422,
                        "PERIODE_INCOHERENTE",
                        "Aucune échéance de cette attribution ne correspond à la période.",
                    )
            else:
                correspondances = []
                for attribution in self.attributions.list_active_by_etudiant(
                    data.etudiant_id
                ):
                    echeance = self.echeances.get_by_attribution_periode(
                        attribution.id, data.periode_concernee
                    )
                    if echeance is not None:
                        correspondances.append((attribution, echeance))
                if len(correspondances) == 0:
                    raise BusinessError(
                        422,
                        "PERIODE_INCOHERENTE",
                        "Aucune échéance active ne correspond à la période.",
                    )
                if len(correspondances) > 1:
                    raise BusinessError(
                        422,
                        "ATTRIBUTION_AMBIGUE",
                        "Plusieurs attributions correspondent : précisez attribution_id.",
                    )
                attribution, echeance = correspondances[0]
            verse = self.paiements.total_verse_echeance(echeance.id)
            if data.montant > echeance.montant_du - verse:
                raise BusinessError(
                    422,
                    "MONTANT_DEPASSE",
                    "Le montant dépasse le reste dû sur cette échéance.",
                )
            solde = max(echeance.montant_du - verse - data.montant, Decimal("0.00"))
            return attribution, echeance, solde

        # CAUTION : rattachée à une attribution, sans échéance.
        attribution = None
        if data.attribution_id is not None:
            attribution = self.attributions.get(data.attribution_id)
            if attribution is None:
                raise BusinessError(
                    422, "ATTRIBUTION_INCOHERENTE", "Attribution inconnue."
                )
            if attribution.demande.etudiant_id != data.etudiant_id:
                raise BusinessError(
                    422,
                    "ATTRIBUTION_INCOHERENTE",
                    "Cette attribution n'appartient pas à l'étudiant indiqué.",
                )
        else:
            actives = self.attributions.list_active_by_etudiant(data.etudiant_id)
            if len(actives) == 0:
                raise BusinessError(
                    422,
                    "ATTRIBUTION_INCOHERENTE",
                    "Aucune attribution active : impossible de rattacher la caution.",
                )
            if len(actives) > 1:
                raise BusinessError(
                    422,
                    "ATTRIBUTION_AMBIGUE",
                    "Plusieurs attributions actives : précisez attribution_id.",
                )
            attribution = actives[0]
        return attribution, None, Decimal("0.00")

    def obtenir_recu(self, auteur: Utilisateur, paiement_id: uuid.UUID) -> Path:
        """Renvoie le chemin du reçu PDF, régénéré si nécessaire (US04)."""
        paiement = self.paiements.get(paiement_id)
        if paiement is None:
            raise BusinessError(404, "PAIEMENT_INTROUVABLE", "Paiement inconnu.")
        chemin = paiement.chemin_pdf
        if not chemin or not Path(chemin).is_file():
            pdf = PdfService().generer_recu(
                paiement, self.db.get(Utilisateur, paiement.etudiant_id)
            )
            paiement.chemin_pdf = str(pdf)
            self.db.commit()
            chemin = str(pdf)
        # Consultation de données financières journalisée (ENF-02f).
        self.audit.log(
            auteur.id, ActionAudit.CONSULTATION, "paiement", paiement.id,
            {"numero_recu": paiement.numero_recu},
        )
        self.db.commit()
        return Path(chemin)
