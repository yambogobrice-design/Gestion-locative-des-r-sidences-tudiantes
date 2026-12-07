"""Quitus de début de semestre : dépôt par l'étudiant, décision du comptable."""

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.exceptions import BusinessError
from app.models import Etudiant, QuitusSemestriel, Utilisateur
from app.models.enums import ActionAudit, Role, StatutQuitusSemestriel
from app.models.referentiel import utcnow
from app.schemas.quitus_semestriel import (
    QuitusSemestrielCreate,
    QuitusSemestrielValidation,
)
from app.services.audit_service import AuditService

STATUTS_ACTIFS = (StatutQuitusSemestriel.EN_ATTENTE, StatutQuitusSemestriel.VALIDE)


class QuitusSemestrielService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)

    def soumettre(
        self, etudiant_user: Utilisateur, data: QuitusSemestrielCreate
    ) -> QuitusSemestriel:
        """US06 : l'étudiant déclare le versement de son semestre."""
        if self.db.get(Etudiant, etudiant_user.id) is None:
            raise BusinessError(404, "ETUDIANT_INTROUVABLE", "Fiche étudiante absente.")
        existant = self.db.scalars(
            select(QuitusSemestriel).where(
                QuitusSemestriel.etudiant_id == etudiant_user.id,
                QuitusSemestriel.semestre == data.semestre,
                QuitusSemestriel.statut.in_(STATUTS_ACTIFS),
            )
        ).first()
        if existant is not None:
            raise BusinessError(
                409,
                "QUITUS_DEJA_SOUMIS",
                "Un quitus est déjà en attente ou validé pour ce semestre.",
                champs={"semestre": data.semestre},
            )
        reference = data.reference_versement.strip().upper()
        deja = self.db.scalars(
            select(QuitusSemestriel.id).where(
                QuitusSemestriel.reference_versement == reference,
                QuitusSemestriel.statut.in_(STATUTS_ACTIFS),
            )
        ).first()
        if deja is not None:
            raise BusinessError(
                409,
                "REFERENCE_DEJA_UTILISEE",
                "Cette référence de versement figure déjà sur un autre quitus.",
                champs={"reference_versement": reference},
            )
        quitus = QuitusSemestriel(
            etudiant_id=etudiant_user.id,
            semestre=data.semestre,
            montant_declare=data.montant_declare,
            reference_versement=reference,
            statut=StatutQuitusSemestriel.EN_ATTENTE,
        )
        self.db.add(quitus)
        self.db.flush()
        self.audit.log(
            etudiant_user.id, ActionAudit.CREATION, "quitus_semestriel", quitus.id,
            {"semestre": data.semestre, "reference_versement": reference},
        )
        self.db.commit()
        return quitus

    def lister(
        self,
        user: Utilisateur,
        semestre: str | None,
        statut: StatutQuitusSemestriel | None,
        page: int,
        taille: int,
    ) -> tuple[list[QuitusSemestriel], int]:
        """L'étudiant ne voit que ses quitus ; le personnel les voit tous."""
        conditions = []
        if user.role == Role.ETUDIANT:
            conditions.append(QuitusSemestriel.etudiant_id == user.id)
        if semestre is not None:
            conditions.append(QuitusSemestriel.semestre == semestre)
        if statut is not None:
            conditions.append(QuitusSemestriel.statut == statut)
        total = self.db.scalar(
            select(func.count()).select_from(QuitusSemestriel).where(*conditions)
        ) or 0
        rows = self.db.scalars(
            select(QuitusSemestriel)
            .where(*conditions)
            .order_by(QuitusSemestriel.date_soumission.desc())
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        return list(rows), total

    def decider(
        self,
        comptable: Utilisateur,
        quitus_id: uuid.UUID,
        data: QuitusSemestrielValidation,
    ) -> QuitusSemestriel:
        """US12 : le comptable valide ou refuse, motif obligatoire en cas de refus."""
        quitus = self.db.get(QuitusSemestriel, quitus_id)
        if quitus is None:
            raise BusinessError(404, "QUITUS_INTROUVABLE", "Quitus inconnu.")
        if quitus.statut != StatutQuitusSemestriel.EN_ATTENTE:
            raise BusinessError(
                409, "QUITUS_DEJA_DECIDE", "Ce quitus a déjà été traité."
            )
        if data.decision == "REFUSER" and not (data.motif or "").strip():
            raise BusinessError(
                422, "MOTIF_REQUIS", "Un motif est requis en cas de refus."
            )
        quitus.statut = (
            StatutQuitusSemestriel.VALIDE
            if data.decision == "VALIDER"
            else StatutQuitusSemestriel.REFUSE
        )
        quitus.motif = (data.motif or "").strip() or None
        quitus.decideur_id = comptable.id
        quitus.date_decision = utcnow()
        self.audit.log(
            comptable.id, ActionAudit.VALIDATION, "quitus_semestriel", quitus.id,
            {"decision": data.decision, "semestre": quitus.semestre},
        )
        self.db.commit()
        return quitus

    def identites(self, ids: set[uuid.UUID]) -> dict[uuid.UUID, Etudiant]:
        if not ids:
            return {}
        rows = self.db.scalars(
            select(Etudiant)
            .options(selectinload(Etudiant.utilisateur))
            .where(Etudiant.utilisateur_id.in_(ids))
        ).all()
        return {e.utilisateur_id: e for e in rows}
