"""DTO Pydantic : validation des entrées et forme des sorties (L2 §4.1)."""

from app.schemas.attestation import AttestationCreate, AttestationOut
from app.schemas.attribution import AttributionCreate, AttributionCreeeOut, AttributionOut
from app.schemas.auth import ConnexionRequest, MoiResponse, TokenResponse
from app.schemas.chambre import ChambreCreate, ChambreOut
from app.schemas.common import ErrorResponse, Money, ORMModel, Page
from app.schemas.demande import (
    DemandeCreate,
    DemandeGestionnaireOut,
    DemandeOut,
    DemandeStatutUpdate,
)
from app.schemas.etat import EtatCreate, EtatOut
from app.schemas.paiement import PaiementCreate, PaiementOut
from app.schemas.quitus import QuitusCreate, QuitusOut
from app.schemas.referentiel import BatimentOut, CampusOut
from app.schemas.score import ScoreOut
from app.schemas.tableau import (
    BatimentStatOut,
    ImpayeOut,
    ImpayesOut,
    TableauBordOut,
)

__all__ = [
    "AttestationCreate",
    "AttestationOut",
    "AttributionCreate",
    "AttributionCreeeOut",
    "AttributionOut",
    "BatimentOut",
    "BatimentStatOut",
    "CampusOut",
    "ChambreCreate",
    "ChambreOut",
    "ConnexionRequest",
    "DemandeCreate",
    "DemandeGestionnaireOut",
    "DemandeOut",
    "DemandeStatutUpdate",
    "ErrorResponse",
    "EtatCreate",
    "EtatOut",
    "ImpayeOut",
    "ImpayesOut",
    "MoiResponse",
    "Money",
    "ORMModel",
    "Page",
    "PaiementCreate",
    "PaiementOut",
    "QuitusCreate",
    "QuitusOut",
    "ScoreOut",
    "TableauBordOut",
    "TokenResponse",
]
