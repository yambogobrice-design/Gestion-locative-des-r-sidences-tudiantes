"""Échéances semestrielles : périodes et calculs de solde (US04, US05)."""

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import EcheanceLoyer
from app.repositories.paiement import PaiementRepository


def periodes_pour(annee_universitaire: str) -> list[tuple[str, date]]:
    """Échéances semestrielles d'une année universitaire.

    Paramètres de démonstration (à confirmer avec la DSG) :
    - S1 (septembre–février) : date limite au 15 janvier ;
    - S2 (mars–août) : date limite au 30 juin.
    """
    y1 = int(annee_universitaire[:4])
    y2 = int(annee_universitaire[5:])
    return [
        (f"{annee_universitaire}-S1", date(y2, 1, 15)),
        (f"{annee_universitaire}-S2", date(y2, 6, 30)),
    ]


def montant_semestriel(loyer_mensuel: Decimal) -> Decimal:
    """Montant dû pour un semestre (loyer mensuel × nombre de mois)."""
    return (Decimal(loyer_mensuel) * settings.LOYER_SEMESTRE).quantize(
        Decimal("0.01")
    )


def solde_echeance(db: Session, echeance: EcheanceLoyer) -> Decimal:
    """Solde d'une échéance = max(0, montant dû − versements rattachés)."""
    verse = PaiementRepository(db).total_verse_echeance(echeance.id)
    return max(echeance.montant_du - verse, Decimal("0.00"))
