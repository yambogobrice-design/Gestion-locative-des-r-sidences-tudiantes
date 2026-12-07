"""Modèles SQLAlchemy du MLD L2 §5.2, importés ensemble pour Base.metadata."""

from app.models.audit import JournalAudit
from app.models.demande import Attribution, DemandeLogement
from app.models.document import AttestationAJour, Quitus
from app.models.enums import (
    ActionAudit,
    GenreBatiment,
    NiveauRisque,
    Role,
    StatutChambre,
    StatutDemande,
    TypeChambre,
    TypeEtatDesLieux,
    TypePaiement,
)
from app.models.etat_des_lieux import EtatDesLieux
from app.models.paiement import EcheanceLoyer, Paiement
from app.models.referentiel import Batiment, Campus, Chambre
from app.models.score import ScoreRisqueRetard
from app.models.utilisateur import Etudiant, Utilisateur

__all__ = [
    "ActionAudit",
    "AttestationAJour",
    "Attribution",
    "Batiment",
    "Campus",
    "Chambre",
    "DemandeLogement",
    "EcheanceLoyer",
    "EtatDesLieux",
    "Etudiant",
    "GenreBatiment",
    "JournalAudit",
    "NiveauRisque",
    "Paiement",
    "Quitus",
    "Role",
    "ScoreRisqueRetard",
    "StatutChambre",
    "StatutDemande",
    "TypeChambre",
    "TypeEtatDesLieux",
    "TypePaiement",
    "Utilisateur",
]
