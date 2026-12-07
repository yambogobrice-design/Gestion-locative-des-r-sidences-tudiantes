"""Couche d'accès aux données : un dépôt par entité (patron Repository)."""

from app.repositories.attestation import AttestationRepository
from app.repositories.attribution import AttributionRepository
from app.repositories.audit import AuditRepository
from app.repositories.campus import BatimentRepository, CampusRepository
from app.repositories.chambre import ChambreRepository
from app.repositories.demande import DemandeRepository
from app.repositories.echeance import EcheanceRepository
from app.repositories.etat import EtatRepository
from app.repositories.paiement import PaiementRepository
from app.repositories.quitus import QuitusRepository
from app.repositories.score import ScoreRepository
from app.repositories.utilisateur import UtilisateurRepository

__all__ = [
    "AttestationRepository",
    "AttributionRepository",
    "AuditRepository",
    "BatimentRepository",
    "CampusRepository",
    "ChambreRepository",
    "DemandeRepository",
    "EcheanceRepository",
    "EtatRepository",
    "PaiementRepository",
    "QuitusRepository",
    "ScoreRepository",
    "UtilisateurRepository",
]
