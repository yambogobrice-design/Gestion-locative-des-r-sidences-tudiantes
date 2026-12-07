"""Quitus de début de semestre : dépôt par l'étudiant, décision du comptable."""

import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.exceptions import BusinessError
from app.models import Etudiant, Paiement, QuitusSemestriel, Utilisateur
from app.models.enums import (
    ActionAudit,
    Role,
    StatutQuitusSemestriel,
    TypePaiement,
)
from app.models.referentiel import utcnow
from app.repositories.paiement import PaiementRepository
from app.schemas.quitus_semestriel import (
    QuitusSemestrielCreate,
    QuitusSemestrielValidation,
)
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.services.pdf_service import PdfService

STATUTS_ACTIFS = (StatutQuitusSemestriel.EN_ATTENTE, StatutQuitusSemestriel.VALIDE)

# Formats acceptés pour la photo de preuve de versement (ENF-02 : images ou PDF).
EXTENSIONS_PREUVE = {".jpg", ".jpeg", ".png", ".webp", ".pdf"}
TAILLE_MAX_PREUVE = 8 * 1024 * 1024  # 8 Mo


class QuitusSemestrielService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)
        self.notifications = NotificationService(db)
        self.paiements = PaiementRepository(db)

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
        # La comptabilité est avertie qu'un rapprochement est attendu.
        self.notifications.notifier_roles(
            [Role.COMPTABLE],
            f"Nouveau quitus de {etudiant_user.prenom} {etudiant_user.nom} "
            f"({reference}) à rapprocher.",
            type_="QUITUS",
            entite_id=quitus.id,
        )
        self.db.commit()
        return quitus

    def joindre_preuve(
        self,
        etudiant_user: Utilisateur,
        quitus_id: uuid.UUID,
        nom_fichier: str,
        contenu: bytes,
    ) -> QuitusSemestriel:
        """L'étudiant joint la photo de sa preuve de versement (reçu bancaire)."""
        quitus = self.db.get(QuitusSemestriel, quitus_id)
        if quitus is None:
            raise BusinessError(404, "QUITUS_INTROUVABLE", "Quitus inconnu.")
        if quitus.etudiant_id != etudiant_user.id:
            raise BusinessError(
                403, "ACCES_REFUSE", "Ce quitus n'est pas le vôtre."
            )
        if quitus.statut != StatutQuitusSemestriel.EN_ATTENTE:
            raise BusinessError(
                409,
                "QUITUS_DEJA_DECIDE",
                "Ce quitus a déjà été traité : la preuve ne peut plus être modifiée.",
            )
        extension = Path(nom_fichier).suffix.lower()
        if extension not in EXTENSIONS_PREUVE:
            raise BusinessError(
                422,
                "FORMAT_INVALIDE",
                "Joignez une image (JPG, PNG, WEBP) ou un PDF.",
            )
        if len(contenu) > TAILLE_MAX_PREUVE:
            raise BusinessError(
                422, "FICHIER_TROP_LOURD", "La preuve ne doit pas dépasser 8 Mo."
            )
        dossier = settings.DOCUMENTS_DIR / "preuves_paiement"
        dossier.mkdir(parents=True, exist_ok=True)
        chemin = dossier / f"quitus_{quitus.id}{extension}"
        chemin.write_bytes(contenu)
        quitus.preuve_paiement = str(chemin.relative_to(settings.DOCUMENTS_DIR))
        self.audit.log(
            etudiant_user.id, ActionAudit.MODIFICATION, "quitus_semestriel", quitus.id,
            {"preuve": "jointe"},
        )
        self.db.commit()
        return quitus

    def obtenir_preuve(self, quitus_id: uuid.UUID) -> Path:
        quitus = self.db.get(QuitusSemestriel, quitus_id)
        if quitus is None:
            raise BusinessError(404, "QUITUS_INTROUVABLE", "Quitus inconnu.")
        if not quitus.preuve_paiement:
            raise BusinessError(404, "PREUVE_ABSENTE", "Aucune preuve jointe.")
        chemin = settings.DOCUMENTS_DIR / quitus.preuve_paiement
        if not chemin.is_file():
            raise BusinessError(404, "PREUVE_ABSENTE", "Fichier de preuve introuvable.")
        return chemin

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
        """US12 : le comptable valide ou refuse, motif obligatoire en cas de refus.

        La validation enregistre le paiement (reçu PDF) sur la base de la preuve
        jointe par l'étudiant, et avertit la DSG que le dossier est finançable.
        """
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
        valider = data.decision == "VALIDER"
        quitus.statut = (
            StatutQuitusSemestriel.VALIDE
            if valider
            else StatutQuitusSemestriel.REFUSE
        )
        quitus.motif = (data.motif or "").strip() or None
        quitus.decideur_id = comptable.id
        quitus.date_decision = utcnow()

        if valider:
            paiement = self._enregistrer_paiement(quitus)
            quitus.paiement_id = paiement.id

        self.audit.log(
            comptable.id, ActionAudit.VALIDATION, "quitus_semestriel", quitus.id,
            {"decision": data.decision, "semestre": quitus.semestre},
        )
        etudiant = self.db.get(Utilisateur, quitus.etudiant_id)
        libelle = f"{etudiant.prenom} {etudiant.nom}" if etudiant else "un étudiant"
        if valider:
            # Le dossier devient finançable : la DSG peut instruire la demande
            # (l'étudiant doit d'abord la déposer dans son espace).
            self.notifications.notifier_roles(
                [Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG],
                f"Paiement validé par la comptabilité pour {libelle} "
                f"({quitus.reference_versement}). L'étudiant peut désormais "
                f"déposer sa demande de logement.",
                type_="PAIEMENT",
                entite_id=quitus.id,
            )
        self.notifications.notifier_etudiant(
            quitus.etudiant_id,
            f"Votre quitus {quitus.semestre} a été "
            f"{'validé' if valider else 'refusé'} par la comptabilité."
            + (f" Motif : {quitus.motif}" if quitus.motif else ""),
            type_="QUITUS",
        )
        self.db.commit()
        return quitus

    def _enregistrer_paiement(self, quitus: QuitusSemestriel) -> Paiement:
        """Crée le paiement semestriel et son reçu à partir du quitus validé."""
        if self.paiements.get_by_reference(quitus.reference_versement) is not None:
            raise BusinessError(
                409,
                "REFERENCE_DEJA_UTILISEE",
                "Un paiement porte déjà cette référence.",
            )
        annee = date.today().year
        seq = self.paiements.count_numero_annee(annee) + 1
        paiement = Paiement(
            reference_paiement=quitus.reference_versement,
            numero_recu=f"RECU-{annee}-{seq:06d}",
            etudiant_id=quitus.etudiant_id,
            attribution_id=None,
            echeance_id=None,
            type=TypePaiement.LOYER,
            montant=quitus.montant_declare,
            periode_concernee=quitus.semestre,
            date_versement=date.today(),
        )
        self.db.add(paiement)
        self.db.flush()
        pdf = PdfService().generer_recu(
            paiement, self.db.get(Utilisateur, quitus.etudiant_id)
        )
        paiement.chemin_pdf = str(pdf)
        self.audit.log(
            quitus.decideur_id, ActionAudit.CREATION, "paiement", paiement.id,
            {"numero_recu": paiement.numero_recu, "origine": "quitus_semestriel"},
        )
        return paiement

    def identites(self, ids: set[uuid.UUID]) -> dict[uuid.UUID, Etudiant]:
        if not ids:
            return {}
        rows = self.db.scalars(
            select(Etudiant)
            .options(selectinload(Etudiant.utilisateur))
            .where(Etudiant.utilisateur_id.in_(ids))
        ).all()
        return {e.utilisateur_id: e for e in rows}
