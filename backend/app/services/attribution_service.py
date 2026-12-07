"""Attribution transactionnelle d'une chambre libre (US03)."""

import uuid
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import BusinessError
from app.models import Attribution, Chambre, DemandeLogement, EcheanceLoyer, Utilisateur
from app.models.enums import ActionAudit, GenreBatiment, Role, StatutChambre, StatutDemande
from app.repositories.attribution import AttributionRepository
from app.repositories.demande import DemandeRepository
from app.services.audit_service import AuditService
from app.services.echeances import montant_semestriel, periodes_pour
from app.services.notification_service import NotificationService

EXTENSIONS_PHOTO = {".jpg", ".jpeg", ".png", ".webp"}
TAILLE_MAX_PHOTO = 8 * 1024 * 1024  # 8 Mo
MAX_PHOTOS_ENTREE = 12


class AttributionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attributions = AttributionRepository(db)
        self.demandes = DemandeRepository(db)
        self.audit = AuditService(db)
        self.notifications = NotificationService(db)

    def attribuer(
        self,
        auteur: Utilisateur,
        demande_id: uuid.UUID,
        chambre_id: uuid.UUID,
        *,
        derogation_mixite: bool = False,
        derogation_type: bool = False,
        date_sortie_prevue: date | None = None,
        autorise_par: str | None = None,
    ) -> tuple[Attribution, DemandeLogement, Chambre]:
        """Attribue une chambre libre à une demande validée (US03).

        Le gestionnaire peut, en cas de manque de places, déroger au bâtiment
        habituel (mixité) ou au type souhaité ; une occupation exceptionnelle
        porte une date de sortie et le nom de la personne qui l'autorise. Ces
        choix sont journalisés.

        La réservation de la place est transactionnelle : la chambre est
        verrouillée (FOR UPDATE sur PostgreSQL) et toutes les écritures
        (attribution, décrément des places, échéances semestrielles,
        changement de statut) sont appliquées dans la même transaction.
        """
        demande = self.demandes.get(demande_id)
        if demande is None:
            raise BusinessError(404, "DEMANDE_INTROUVABLE", "Demande inconnue.")
        if self.attributions.get_by_demande(demande_id) is not None:
            raise BusinessError(
                409,
                "ATTRIBUTION_EXISTANTE",
                "Cette demande a déjà fait l'objet d'une attribution.",
            )
        if demande.statut != StatutDemande.VALIDEE:
            raise BusinessError(
                409,
                "DEMANDE_NON_VALIDEE",
                "Seule une demande validée peut être attribuée.",
            )
        chambre = self.db.execute(
            select(Chambre).where(Chambre.id == chambre_id).with_for_update()
        ).scalar_one_or_none()
        if chambre is None:
            raise BusinessError(404, "CHAMBRE_INTROUVABLE", "Chambre inconnue.")
        if chambre.batiment.campus_id != demande.campus_id:
            raise BusinessError(
                409,
                "CHAMBRE_INCOMPATIBLE",
                "La chambre n'est pas située sur le campus demandé.",
            )
        if date_sortie_prevue is not None and not (autorise_par or "").strip():
            raise BusinessError(
                422,
                "AUTORISATION_REQUISE",
                "Une occupation exceptionnelle doit indiquer qui l'autorise.",
            )
        if chambre.type_chambre != demande.type_chambre_souhaite and not derogation_type:
            raise BusinessError(
                409,
                "CHAMBRE_INCOMPATIBLE",
                "Le type de la chambre ne correspond pas à la demande.",
            )
        if chambre.en_maintenance:
            raise BusinessError(
                409, "CHAMBRE_EN_MAINTENANCE", "Cette chambre est en maintenance."
            )
        if chambre.places_disponibles <= 0:
            raise BusinessError(
                409, "CHAMBRE_COMPLETE", "Cette chambre n'a plus de place libre."
            )
        if not derogation_mixite:
            self._verifier_batiment(demande, chambre)

        chambre.places_disponibles -= 1
        chambre.statut = StatutChambre.ATTRIBUEE
        attribution = Attribution(
            demande_id=demande.id,
            chambre_id=chambre.id,
            date_sortie_prevue=date_sortie_prevue,
        )
        demande.statut = StatutDemande.ATTRIBUEE
        self.db.add(attribution)
        try:
            self.db.flush()
            # Échéances semestrielles créées à l'attribution (paramètres démo).
            for periode, date_echeance in periodes_pour(demande.annee_universitaire):
                self.db.add(
                    EcheanceLoyer(
                        attribution_id=attribution.id,
                        periode_concernee=periode,
                        date_echeance=date_echeance,
                        montant_du=montant_semestriel(chambre.loyer_mensuel),
                    )
                )
            details = {"demande_id": str(demande.id), "chambre_id": str(chambre.id)}
            if derogation_mixite:
                details["derogation_mixite"] = True
            if derogation_type:
                details["derogation_type"] = True
            if date_sortie_prevue is not None:
                details["date_sortie_prevue"] = date_sortie_prevue.isoformat()
                details["autorise_par"] = (autorise_par or "").strip()
            self.audit.log(
                auteur.id, ActionAudit.CREATION, "attribution", attribution.id, details
            )
            # Le concierge du campus reçoit le dossier à traiter (réception,
            # photos d'entrée et remise des clés).
            self.notifications.notifier_roles(
                [Role.CONCIERGE],
                f"Nouveau dossier à traiter : {demande.etudiant.utilisateur.prenom} "
                f"{demande.etudiant.utilisateur.nom} → chambre "
                f"{chambre.batiment.code}-{chambre.numero}.",
                type_="DOSSIER",
                entite_id=attribution.id,
                campus_id=chambre.batiment.campus_id,
            )
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessError(
                409,
                "CHAMBRE_COMPLETE",
                "La chambre vient d'être complétée par une autre attribution.",
            ) from exc
        return attribution, demande, chambre

    def valider_dossier(
        self, auteur: Utilisateur, attribution_id: uuid.UUID
    ) -> Attribution:
        """Le concierge réceptionne et valide le dossier (avant remise des clés).

        La DSG est notifiée : elle suit ainsi l'avancement sur son tableau de bord.
        """
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        if attribution.chambre.batiment.campus_id != auteur.campus_id:
            raise BusinessError(
                403,
                "ACCES_REFUSE",
                "Cette attribution ne relève pas de votre campus.",
            )
        if attribution.dossier_valide:
            raise BusinessError(
                409, "DOSSIER_DEJA_VALIDE", "Ce dossier a déjà été validé."
            )
        attribution.dossier_valide = True
        self.audit.log(
            auteur.id,
            ActionAudit.VALIDATION,
            "attribution",
            attribution.id,
            {"dossier_valide": True},
        )
        self.notifications.notifier_roles(
            [Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG],
            f"Dossier réceptionné par le concierge : "
            f"{attribution.demande.etudiant.utilisateur.prenom} "
            f"{attribution.demande.etudiant.utilisateur.nom} "
            f"({attribution.chambre.batiment.code}-{attribution.chambre.numero}).",
            type_="DOSSIER",
            entite_id=attribution.id,
        )
        self.db.commit()
        return attribution

    @staticmethod
    def _verifier_batiment(demande: DemandeLogement, chambre: Chambre) -> None:
        """Bâtiments garçons ou filles : refus si le sexe de l'étudiant ne correspond pas
        et que la mixité n'est pas autorisée pour ce bâtiment."""
        sexe = demande.etudiant.sexe
        batiment = chambre.batiment
        if sexe is None or batiment.mixite_autorisee:
            return
        attendu = "F" if batiment.genre_habituel == GenreBatiment.FEMININ else "M"
        if sexe != attendu:
            raise BusinessError(
                409,
                "BATIMENT_INCOMPATIBLE",
                f"Le bâtiment {batiment.code} n'accueille pas ce profil.",
            )

    def lister(
        self,
        user: Utilisateur,
        campus_id: uuid.UUID | None,
        actives: bool | None,
        chambre_id: uuid.UUID | None,
        page: int,
        taille: int,
    ):
        # Le concierge ne voit que les attributions de son campus (ENF-02).
        if user.role == Role.CONCIERGE:
            if user.campus_id is None:
                raise BusinessError(
                    403,
                    "ACCES_REFUSE",
                    "Aucun campus ne vous est affecté : accès impossible.",
                )
            campus_id = user.campus_id
        return self.attributions.list(campus_id, actives, chambre_id, page, taille)

    # --- Photos d'entrée (concierge) ----------------------------------------------------

    def _dossier_photos(self, attribution_id: uuid.UUID) -> Path:
        return settings.DOCUMENTS_DIR / "photos_entree" / str(attribution_id)

    def _verifier_perimetre_concierge(self, auteur: Utilisateur, attribution: Attribution) -> None:
        if auteur.campus_id is None or attribution.chambre.batiment.campus_id != auteur.campus_id:
            raise BusinessError(
                403, "ACCES_REFUSE", "Cette attribution ne relève pas de votre campus."
            )

    def ajouter_photos_entree(
        self, auteur: Utilisateur, attribution_id: uuid.UUID, fichiers: list[tuple[str, bytes]]
    ) -> list[str]:
        """Enregistre les photos d'entrée prises par le concierge (ENF-04).

        Les photos sont conservées dans le volume privé des documents et
        consultables par le concierge et la DSG.
        """
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        self._verifier_perimetre_concierge(auteur, attribution)
        dossier = self._dossier_photos(attribution_id)
        existantes = sorted(dossier.glob("photo_*")) if dossier.is_dir() else []
        if len(existantes) + len(fichiers) > MAX_PHOTOS_ENTREE:
            raise BusinessError(
                422, "TROP_DE_PHOTOS", f"Au plus {MAX_PHOTOS_ENTREE} photos d'entrée."
            )
        for nom, contenu in fichiers:
            extension = Path(nom).suffix.lower()
            if extension not in EXTENSIONS_PHOTO:
                raise BusinessError(
                    422, "FORMAT_INVALIDE", "Joignez des images JPG, PNG ou WEBP."
                )
            if len(contenu) > TAILLE_MAX_PHOTO:
                raise BusinessError(
                    422, "FICHIER_TROP_LOURD", "Chaque photo ne doit pas dépasser 8 Mo."
                )
        dossier.mkdir(parents=True, exist_ok=True)
        noms = []
        numero = len(existantes)
        for nom, contenu in fichiers:
            numero += 1
            extension = Path(nom).suffix.lower() or ".jpg"
            chemin = dossier / f"photo_{numero:03d}{extension}"
            chemin.write_bytes(contenu)
            noms.append(chemin.name)
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "attribution", attribution_id,
            {"photos_entree": noms},
        )
        self.db.commit()
        return noms

    def lister_photos_entree(
        self, auteur: Utilisateur, attribution_id: uuid.UUID
    ) -> list[str]:
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        if auteur.role == Role.CONCIERGE:
            self._verifier_perimetre_concierge(auteur, attribution)
        dossier = self._dossier_photos(attribution_id)
        if not dossier.is_dir():
            return []
        return sorted(p.name for p in dossier.glob("photo_*"))

    def obtenir_photo_entree(
        self, auteur: Utilisateur, attribution_id: uuid.UUID, nom: str
    ) -> Path:
        # Le nom est validé contre la liste réelle du dossier (pas de traversée).
        if nom not in self.lister_photos_entree(auteur, attribution_id):
            raise BusinessError(404, "PHOTO_INTROUVABLE", "Photo introuvable.")
        return self._dossier_photos(attribution_id) / nom
