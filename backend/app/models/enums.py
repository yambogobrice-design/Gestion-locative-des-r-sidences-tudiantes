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
    """EN_INSTRUCTION et LISTE_ATTENTE : étapes d'instruction affichées par les écrans DSG.
    ANNULEE : retirée par l'étudiant lui-même avant toute attribution."""

    EN_ATTENTE = "EN_ATTENTE"
    EN_INSTRUCTION = "EN_INSTRUCTION"
    LISTE_ATTENTE = "LISTE_ATTENTE"
    VALIDEE = "VALIDEE"
    ATTRIBUEE = "ATTRIBUEE"
    REJETEE = "REJETEE"
    ANNULEE = "ANNULEE"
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


class StatutQuitusSemestriel(str, enum.Enum):
    """Quitus de début de semestre déposé par l'étudiant (US06), décidé par le comptable (US12)."""

    EN_ATTENTE = "EN_ATTENTE"
    VALIDE = "VALIDE"
    REFUSE = "REFUSE"


class StatutAnalyseVisuelle(str, enum.Enum):
    """Passeport de chambre (US13) : proposition de retenue jamais appliquée sans validation DSG."""

    A_VERIFIER = "A_VERIFIER"
    PROPOSEE = "PROPOSEE"
    VALIDEE = "VALIDEE"
    REJETEE = "REJETEE"
