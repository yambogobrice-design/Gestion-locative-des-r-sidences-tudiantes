"""Accès au portail : connexion et profil courant (ENF-01)."""

import uuid

from pydantic import BaseModel, Field

from app.models.enums import Role
from app.schemas.common import ORMModel


class ConnexionRequest(BaseModel):
    identifiant: str = Field(min_length=1, max_length=50)
    mot_de_passe: str = Field(min_length=1, max_length=255)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    profil: str


class MoiResponse(ORMModel):
    id: uuid.UUID
    nom: str
    prenom: str
    role: Role
    campus_id: uuid.UUID | None = None
    matricule: str | None = None
    identifiant: str | None = None
    email: str | None = None
    sexe: str | None = None
    autorisation_acces_valide: bool | None = None
