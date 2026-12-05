"""Sécurité : hachage bcrypt des mots de passe et jetons JWT (ENF-01)."""

import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.core.config import settings


def hash_password(mot_de_passe: str) -> str:
    """Hache un mot de passe avec bcrypt ; jamais stocké en clair (ENF-01)."""
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(mot_de_passe: str, mot_de_passe_hash: str) -> bool:
    """Vérifie un mot de passe contre son empreinte bcrypt."""
    try:
        return bcrypt.checkpw(
            mot_de_passe.encode("utf-8"), mot_de_passe_hash.encode("utf-8")
        )
    except ValueError:
        return False


def create_access_token(
    user_id: uuid.UUID, role: str, expires_minutes: int | None = None
) -> str:
    """Crée un jeton JWT portant l'identité et le profil de l'utilisateur."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes or settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Décode et vérifie un jeton JWT ; lève ValueError s'il est invalide."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise ValueError("Jeton invalide") from exc
