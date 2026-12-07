"""Journalisation des actions métier (ENF-06)."""

import json
import uuid

from sqlalchemy.orm import Session

from app.models.enums import ActionAudit
from app.repositories.audit import AuditRepository


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = AuditRepository(db)

    def log(
        self,
        auteur_id: uuid.UUID,
        action: ActionAudit,
        entite: str,
        entite_id: uuid.UUID,
        details: dict | None = None,
    ) -> None:
        """Inscrit une trace horodatée (date et auteur, ENF-06)."""
        self.repository.create(
            auteur_id=auteur_id,
            action=action,
            entite=entite,
            entite_id=entite_id,
            details=json.dumps(details, default=str) if details else None,
        )
