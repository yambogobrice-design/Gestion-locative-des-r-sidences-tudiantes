"""Dépendances d'authentification et de contrôle d'accès (RBAC, ENF-01/02)."""

import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.exceptions import BusinessError
from app.models import Utilisateur
from app.models.enums import Role
from app.repositories.utilisateur import UtilisateurRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Utilisateur:
    """Charge l'utilisateur à partir du jeton JWT (401 sinon)."""
    if credentials is None:
        raise BusinessError(401, "JETON_ABSENT", "Jeton d'authentification absent.")
    try:
        payload = decode_token(credentials.credentials)
    except ValueError as exc:
        raise BusinessError(401, "JETON_INVALIDE", "Jeton invalide ou expiré.") from exc
    try:
        user_id = uuid.UUID(payload.get("sub", ""))
    except ValueError as exc:
        raise BusinessError(401, "JETON_INVALIDE", "Jeton invalide ou expiré.") from exc
    user = UtilisateurRepository(db).get(user_id)
    if user is None or not user.actif:
        raise BusinessError(401, "COMPTE_INACTIF", "Compte introuvable ou désactivé.")
    return user


def require_roles(*roles: Role):
    """Refuse (403) les profils non autorisés sur une route."""

    def checker(user: Utilisateur = Depends(get_current_user)) -> Utilisateur:
        if user.role not in roles:
            raise BusinessError(
                403,
                "ACCES_REFUSE",
                "Votre profil n'est pas autorisé à effectuer cette action.",
            )
        return user

    return checker
