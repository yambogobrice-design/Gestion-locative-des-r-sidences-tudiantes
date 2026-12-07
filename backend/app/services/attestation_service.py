"""Attestations « à jour » (US12)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import AttestationAJour, Etudiant, Utilisateur
from app.models.enums import ActionAudit
from app.repositories.attestation import AttestationRepository
from app.repositories.attribution import AttributionRepository
from app.repositories.echeance import EcheanceRepository
from app.services.audit_service import AuditService
from app.services.echeances import solde_echeance


class AttestationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attestations = AttestationRepository(db)
        self.attributions = AttributionRepository(db)
        self.echeances = EcheanceRepository(db)
        self.audit = AuditService(db)

    def delivrer(
        self, auteur: Utilisateur, etudiant_id: uuid.UUID, annee_concernee: str
    ) -> tuple[AttestationAJour, bool]:
        """Délivre l'attestation si l'étudiant n'a aucun impayé (US12)."""
        etudiant = self.db.get(Etudiant, etudiant_id)
        if etudiant is None:
            raise BusinessError(404, "ETUDIANT_INTROUVABLE", "Étudiant inconnu.")
        existante = self.attestations.get_valide(etudiant_id, annee_concernee)
        if existante is not None:
            return existante, False

        total_du = Decimal("0.00")
        for attribution in self.attributions.list_active_by_etudiant(etudiant_id):
            if attribution.demande.annee_universitaire != annee_concernee:
                continue
            for echeance in self.echeances.list_by_attribution(attribution.id):
                if echeance.date_echeance < date.today():
                    total_du += solde_echeance(self.db, echeance)
        if total_du > 0:
            raise BusinessError(
                409,
                "IMPAYE",
                "L'étudiant présente un impayé : attestation refusée.",
                champs={"montant_du": f"{total_du:.2f}"},
            )

        seq = self.attestations.count_total() + 1
        attestation = AttestationAJour(
            etudiant_id=etudiant_id,
            numero_attestation=f"ATT-{annee_concernee[:4]}-{seq:06d}",
            annee_concernee=annee_concernee,
            date_delivrance=date.today(),
            est_valide=True,
        )
        self.db.add(attestation)
        self.db.flush()
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "attestation_a_jour", attestation.id,
            {"etudiant_id": str(etudiant_id), "annee_concernee": annee_concernee},
        )
        self.db.commit()
        return attestation, True
