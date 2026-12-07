"""Configuration de l'application ResiGest (pydantic-settings)."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Paramètres lus depuis les variables d'environnement et le fichier .env."""

    APP_NAME: str = "ResiGest API"
    API_V1_PREFIX: str = "/api/v1"

    # Base de données : PostgreSQL recommandé (ADR-03), SQLite accepté en local.
    DATABASE_URL: str = "sqlite:///./resigest.db"

    # Sécurité (ENF-01)
    JWT_SECRET: str = "dev-secret-a-changer"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 480

    # Documents générés (reçus et quitus PDF), volume privé (ENF-04)
    DOCUMENTS_DIR: Path = Path("data/documents")

    # Composant IA (US13) : chemin du modèle joblib entraîné hors ligne dans ia/.
    # Vide si aucun modèle n'est disponible (l'API répond alors 503).
    MODEL_PATH: str = ""
    MODEL_VERSION: str = "v1"

    # Origines autorisées (CORS) : Next.js et Vite en développement
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    # Démonstration : nombre de mois couverts par un loyer semestriel
    LOYER_SEMESTRE: int = 6

    # Démonstration : caution demandée à l'attribution (hors renouvellement), en FCFA
    CAUTION_FCFA: int = 50000

    # Passeport de chambre (US13) : dossier contenant le paquet passeport_chambre.
    # Vide = dossier ia/ du dépôt, à côté de backend/.
    IA_DIR: str = ""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )


settings = Settings()
