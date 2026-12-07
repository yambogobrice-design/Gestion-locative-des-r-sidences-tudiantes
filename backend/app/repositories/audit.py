"""Journal d'audit (ENF-06)."""

import uuid

from sqlalchemy.orm import Session

from app.models import JournalAudit
from app.models.enums import ActionAudit


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        auteur_id: uuid.UUID,
        action: ActionAudit,
        entite: str,
        entite_id: uuid.UUID,
        details: str | None = None,
    ) -> JournalAudit:
        trace = JournalAudit(
            auteur_id=auteur_id,
            action=action,
            entite=entite,
            entite_id=entite_id,
            details=details,
        )
        self.db.add(trace)
        return trace
