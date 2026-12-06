"""Comptes utilisateurs."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Utilisateur


class UtilisateurRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, user_id: uuid.UUID) -> Utilisateur | None:
        return self.db.get(Utilisateur, user_id)

    def get_by_identifiant(self, identifiant: str) -> Utilisateur | None:
        return self.db.scalars(
            select(Utilisateur).where(Utilisateur.identifiant == identifiant)
        ).first()
