"""Score indicatif de risque de retard (US13, ADR-02).

Le modèle (régression logistique entraînée hors ligne dans ia/) est chargé
via joblib. Sans modèle disponible, l'API répond 503 MODELE_INDISPONIBLE.
Le score reste une aide au tri pour le comptable : aucune sanction
automatique (L2 §7).
"""

import uuid
from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import BusinessError
from app.models import EcheanceLoyer, Etudiant, Utilisateur
from app.models.enums import ActionAudit, NiveauRisque
from app.repositories.campus import CampusRepository
from app.repositories.echeance import EcheanceRepository
from app.repositories.paiement import PaiementRepository
from app.repositories.score import ScoreRepository
from app.services.audit_service import AuditService
from app.services.echeances import solde_echeance


class ScoringStrategy(ABC):
    """Interface commune des stratégies de scoring (patron Strategy)."""

    version: str

    @abstractmethod
    def predire(self, variables: list[float]) -> float:
        """Renvoie la probabilité de retard (entre 0 et 1)."""


class StrategieModeleJoblib(ScoringStrategy):
    """Pipeline scikit-learn (StandardScaler + LogisticRegression) local."""

    def __init__(self, chemin: Path) -> None:
        try:
            import joblib
        except ImportError as exc:
            raise BusinessError(
                503,
                "MODELE_INDISPONIBLE",
                "La bibliothèque joblib n'est pas installée (composant IA).",
            ) from exc
        if not chemin.is_file():
            raise BusinessError(
                503,
                "MODELE_INDISPONIBLE",
                "Le modèle de scoring n'est pas disponible sur ce serveur.",
            )
        self._pipeline = joblib.load(chemin)
        self.version = settings.MODEL_VERSION or chemin.stem

    def predire(self, variables: list[float]) -> float:
        proba = float(self._pipeline.predict_proba([variables])[0][1])
        return max(0.0, min(1.0, proba))


def obtenir_strategie() -> ScoringStrategy:
    """Charge le modèle configuré ; 503 s'il est indisponible."""
    if not settings.MODEL_PATH:
        raise BusinessError(
            503,
            "MODELE_INDISPONIBLE",
            "Aucun modèle configuré (MODEL_PATH vide).",
        )
    return StrategieModeleJoblib(Path(settings.MODEL_PATH))


def niveau_pour(probabilite: float) -> NiveauRisque:
    """Seuils de démonstration, fixés à l'étape de validation (L2 §7)."""
    if probabilite < 0.34:
        return NiveauRisque.FAIBLE
    if probabilite < 0.67:
        return NiveauRisque.MODERE
    return NiveauRisque.ELEVE


def calculer_variables(db: Session, etudiant_id: uuid.UUID, echeance: EcheanceLoyer) -> list[float]:
    """Variables du modèle, calculées sur les seules échéances antérieures
    (pas de fuite d'information, L2 §7) :
    [retards sur 6 dernières échéances, retard moyen (jours), part payée à
    temps, montant restant dû, nombre d'échéances passées].
    """
    paiements = PaiementRepository(db)
    passees = EcheanceRepository(db).list_by_attribution(echeance.attribution_id)
    passees = [e for e in passees if e.date_echeance < echeance.date_echeance]
    passees.sort(key=lambda e: e.date_echeance, reverse=True)
    dernieres = passees[:6]

    retards = 0
    jours_retard: list[int] = []
    a_temps = 0
    for e in dernieres:
        versements = paiements.list_by_echeance(e.id)
        if not versements:
            retards += 1
            continue
        premier = min(v.date_versement for v in versements)
        retard_jours = (premier - e.date_echeance).days
        if retard_jours > 0:
            retards += 1
            jours_retard.append(retard_jours)
        else:
            a_temps += 1

    retard_moyen = float(sum(jours_retard) / len(jours_retard)) if jours_retard else 0.0
    part_a_temps = a_temps / len(dernieres) if dernieres else 1.0
    restant = float(solde_echeance(db, echeance))
    return [float(retards), retard_moyen, part_a_temps, restant, float(len(passees))]


class ScoringService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.scores = ScoreRepository(db)
        self.audit = AuditService(db)

    def _score_pour(self, strategie: ScoringStrategy, echeance: EcheanceLoyer):
        existant = self.scores.get_by_echeance_version(
            echeance.id, strategie.version
        )
        if existant is not None:
            return existant
        etudiant_id = echeance.attribution.demande.etudiant_id
        variables = calculer_variables(self.db, etudiant_id, echeance)
        probabilite = strategie.predire(variables)
        score = self.scores.remplacer(
            echeance.id, strategie.version, probabilite, niveau_pour(probabilite)
        )
        return score

    def _construire(self, score) -> dict:
        echeance = score.echeance
        return {
            "etudiant_id": echeance.attribution.demande.etudiant_id,
            "echeance_id": echeance.id,
            "periode_concernee": echeance.periode_concernee,
            "date_echeance": echeance.date_echeance,
            "probabilite_retard": score.probabilite_retard,
            "niveau": score.niveau,
            "version_modele": score.version_modele,
            "date_calcul": score.date_calcul,
        }

    def lister_campus(
        self, auteur: Utilisateur, campus_id: uuid.UUID, mois: str | None,
        page: int, taille: int,
    ) -> tuple[list[dict], int]:
        if CampusRepository(self.db).get(campus_id) is None:
            raise BusinessError(404, "CAMPUS_INTROUVABLE", "Campus inconnu.")
        strategie = obtenir_strategie()
        echeances = EcheanceRepository(self.db).list_campus(campus_id, mois=mois)
        scores = [self._score_pour(strategie, e) for e in echeances]
        self.db.commit()
        scores.sort(key=lambda s: s.probabilite_retard, reverse=True)
        total = len(scores)
        items = [
            self._construire(s)
            for s in scores[(page - 1) * taille : (page - 1) * taille + taille]
        ]
        self.audit.log(
            auteur.id, ActionAudit.CONSULTATION, "score_risque_retard", auteur.id,
            {"campus_id": str(campus_id), "mois": mois},
        )
        self.db.commit()
        return items, total

    def lister_etudiant(
        self, auteur: Utilisateur, etudiant_id: uuid.UUID, mois: str | None,
        page: int, taille: int,
    ) -> tuple[list[dict], int]:
        etudiant = self.db.get(Etudiant, etudiant_id)
        if etudiant is None:
            raise BusinessError(404, "ETUDIANT_INTROUVABLE", "Étudiant inconnu.")
        strategie = obtenir_strategie()
        echeances = EcheanceRepository(self.db).list_by_etudiant(
            etudiant_id, mois=mois
        )
        scores = [self._score_pour(strategie, e) for e in echeances]
        self.db.commit()
        scores.sort(key=lambda s: s.echeance.date_echeance, reverse=True)
        total = len(scores)
        items = [
            self._construire(s)
            for s in scores[(page - 1) * taille : (page - 1) * taille + taille]
        ]
        self.audit.log(
            auteur.id, ActionAudit.CONSULTATION, "score_risque_retard", etudiant_id,
            {"mois": mois},
        )
        self.db.commit()
        return items, total
