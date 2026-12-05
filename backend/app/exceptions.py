"""Erreurs métier au format unifié du contrat d'API (L2 §4.1)."""


class BusinessError(Exception):
    """Erreur métier traduite en réponse HTTP au format
    {"code", "message", "champs"}."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        champs: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.champs = champs
        super().__init__(message)
