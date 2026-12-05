"""Éléments communs : pagination, montants, erreurs, base ORM."""

from decimal import Decimal
from typing import Annotated, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

T = TypeVar("T")

# Montants en FCFA : NUMERIC(10,2) en base, transmis en chaîne à deux
# décimales dans le JSON (contrat d'API L2 §4.1).
Money = Annotated[
    Decimal,
    Field(max_digits=12, decimal_places=2),
    PlainSerializer(lambda v: f"{v:.2f}", return_type=str),
]


class ORMModel(BaseModel):
    """Schéma de sortie sérialisable depuis un objet SQLAlchemy."""

    model_config = ConfigDict(from_attributes=True)


class Page(ORMModel, Generic[T]):
    """Liste paginée : page = 1 et taille = 20 par défaut (L2 §4.1)."""

    items: list[T]
    page: int
    taille: int
    total: int


class ErrorResponse(BaseModel):
    """Format d'erreur unifié, y compris pour la validation FastAPI."""

    code: str
    message: str
    champs: dict[str, str] | None = None
