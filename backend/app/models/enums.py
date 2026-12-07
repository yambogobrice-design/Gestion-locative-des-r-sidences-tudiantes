"""Énumérations du domaine, stockées en VARCHAR avec contrainte CHECK (ADR-03)."""

import enum


class Role(str, enum.Enum):
    """Profils utilisateurs (L1 §1.4 ; RESPONSABLE_DSG ajouté pour US05)."""

    ETUDIANT = "ETUDIANT"
    GESTIONNAIRE_DSG = "GESTIONNAIRE_DSG"
    RESPONSABLE_DSG = "RESPONSABLE_DSG"
    CONCIERGE = "CONCIERGE"
    COMPTABLE = "COMPTABLE"


class TypeChambre(str, enum.Enum):
    SIMPLE = "SIMPLE"
    DOUBLE = "DOUBLE"


class StatutChambre(str, enum.Enum):
    LIBRE = "LIBRE"
    ATTRIBUEE = "ATTRIBUEE"
    OCCUPEE = "OCCUPEE"


class StatutDemande(str, enum.Enum):
    EN_ATTENTE = "EN_ATTENTE"
    VALIDEE = "VALIDEE"
    ATTRIBUEE = "ATTRIBUEE"
    REJETEE = "REJETEE"
    CLOTUREE = "CLOTUREE"


class TypePaiement(str, enum.Enum):
    LOYER = "LOYER"
    CAUTION = "CAUTION"


class TypeEtatDesLieux(str, enum.Enum):
    ENTREE = "ENTREE"
    SORTIE = "SORTIE"


class ActionAudit(str, enum.Enum):
    CREATION = "CREATION"
    MODIFICATION = "MODIFICATION"
    VALIDATION = "VALIDATION"
    SUPPRESSION = "SUPPRESSION"
    CONSULTATION = "CONSULTATION"


class NiveauRisque(str, enum.Enum):
    FAIBLE = "FAIBLE"
    MODERE = "MODERE"
    ELEVE = "ELEVE"


class GenreBatiment(str, enum.Enum):
    FEMININ = "FEMININ"
    MASCULIN = "MASCULIN"
