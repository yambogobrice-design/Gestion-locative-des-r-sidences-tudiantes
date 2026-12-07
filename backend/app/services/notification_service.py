"""Notifications internes : création, lecture et listage par destinataire."""

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models import Notification, Utilisateur
from app.models.enums import Role


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def notifier(
        self,
        destinataire_ids: set[uuid.UUID] | list[uuid.UUID],
        type_: str,
        message: str,
        entite_id: uuid.UUID | None = None,
    ) -> None:
        """Crée une notification pour chaque destinataire (même transaction)."""
        for destinataire_id in dict.fromkeys(destinataire_ids or []):
            self.db.add(
                Notification(
                    destinataire_id=destinataire_id,
                    type=type_,
                    message=message[:500],
                    entite_id=entite_id,
                )
            )

    def notifier_roles(
        self,
        roles: list[Role],
        message: str,
        type_: str = "INFO",
        entite_id: uuid.UUID | None = None,
        campus_id: uuid.UUID | None = None,
    ) -> None:
        """Notifie tous les comptes actifs des profils indiqués (option : un campus)."""
        conditions = [
            Utilisateur.role.in_(roles),
            Utilisateur.actif.is_(True),
        ]
        if campus_id is not None:
            conditions.append(Utilisateur.campus_id == campus_id)
        destinataires = self.db.scalars(
            select(Utilisateur.id).where(*conditions)
        ).all()
        self.notifier(destinataires, type_, message, entite_id)

    def lister(self, user: Utilisateur, non_lues: bool | None) -> list[Notification]:
        conditions = [Notification.destinataire_id == user.id]
        if non_lues:
            conditions.append(Notification.lu.is_(False))
        return list(
            self.db.scalars(
                select(Notification)
                .where(*conditions)
                .order_by(Notification.cree_le.desc())
                .limit(50)
            ).all()
        )

    def compte_non_lues(self, user: Utilisateur) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(Notification)
                .where(
                    Notification.destinataire_id == user.id,
                    Notification.lu.is_(False),
                )
            )
            or 0
        )

    def marquer_lues(self, user: Utilisateur, ids: list[uuid.UUID] | None) -> None:
        """Marque comme lues les notifications indiquées (toutes si aucune)."""
        requete = update(Notification).where(
            Notification.destinataire_id == user.id,
            Notification.lu.is_(False),
        )
        if ids:
            requete = requete.where(Notification.id.in_(ids))
        self.db.execute(requete)
        self.db.commit()

    def notifier_etudiant(self, etudiant_id: uuid.UUID, message: str, type_: str = "INFO") -> None:
        self.notifier({etudiant_id}, type_, message)
