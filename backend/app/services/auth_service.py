"""Authentification : connexion et profil courant (ENF-01)."""

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token, verify_password
from app.exceptions import BusinessError
from app.repositories.utilisateur import UtilisateurRepository
from app.schemas.auth import TokenResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.utilisateurs = UtilisateurRepository(db)

    def connexion(self, identifiant: str, mot_de_passe: str) -> TokenResponse:
        """Vérifie les identifiants et délivre un jeton JWT."""
        user = self.utilisateurs.get_by_identifiant(identifiant)
        if user is None or not verify_password(mot_de_passe, user.mot_de_passe_hash):
            raise BusinessError(401, "IDENTIFIANTS_INVALIDES", "Identifiants invalides.")
        if not user.actif:
            raise BusinessError(403, "COMPTE_DESACTIVE", "Compte désactivé.")
        token = create_access_token(user.id, user.role.value)
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.JWT_EXPIRE_MINUTES * 60,
            profil=user.role.value,
        )
