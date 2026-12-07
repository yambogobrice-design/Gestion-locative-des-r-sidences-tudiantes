"""Passeport intelligent de chambre (US13), branché sur le module ia/passeport_chambre.

Le concierge envoie les photos d'entrée et de sortie, corrige les constats ; le
gestionnaire DSG valide ou rejette la retenue proposée. Rien n'est appliqué sans
cette validation. Les photos ne sont pas conservées (ENF-02).
"""

import importlib
import json
import sys
import uuid
from decimal import Decimal
from pathlib import Path
from types import ModuleType

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.exceptions import BusinessError
from app.models import AnalyseVisuelle, Attribution, Batiment, Chambre, Utilisateur
from app.models.enums import (
    ActionAudit,
    Role,
    StatutAnalyseVisuelle,
    TypeEtatDesLieux,
)
from app.models.referentiel import utcnow
from app.repositories.attribution import AttributionRepository
from app.repositories.etat import EtatRepository
from app.repositories.paiement import PaiementRepository
from app.schemas.analyse_visuelle import (
    AnalyseValidation,
    AnalyseVisuelleOut,
    ConstatAjout,
    ConstatDecision,
    ZoneVerifiee,
)
from app.services.audit_service import AuditService

# Codes d'erreur du module IA traduits en statut HTTP (422 par défaut).
STATUT_HTTP = {
    "CONSTAT_INTROUVABLE": 404,
    "ZONE_INTROUVABLE": 404,
    "DEJA_VALIDEE": 409,
    "CONSTATS_A_VERIFIER": 409,
}
MAX_PAIRES = 12
TAILLE_MAX_PHOTO = 8 * 1024 * 1024


def charger_module() -> ModuleType:
    """Importe passeport_chambre depuis IA_DIR, ou le dossier ia/ voisin du backend."""
    dossier = (
        Path(settings.IA_DIR)
        if settings.IA_DIR
        else Path(__file__).resolve().parents[3] / "ia"
    )
    if dossier.is_dir() and str(dossier) not in sys.path:
        sys.path.append(str(dossier))
    try:
        return importlib.import_module("passeport_chambre")
    except ImportError as exc:
        raise BusinessError(
            503,
            "MODULE_IA_INDISPONIBLE",
            "L'analyse des photos n'est pas disponible sur ce serveur.",
        ) from exc


def _statut(resultat: dict) -> StatutAnalyseVisuelle:
    if resultat.get("statut") == "VALIDEE":
        return StatutAnalyseVisuelle.VALIDEE
    if resultat.get("statut") == "A_VERIFIER":
        return StatutAnalyseVisuelle.A_VERIFIER
    return StatutAnalyseVisuelle.PROPOSEE


class AnalyseVisuelleService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.attributions = AttributionRepository(db)
        self.etats = EtatRepository(db)
        self.paiements = PaiementRepository(db)
        self.audit = AuditService(db)

    # --- lecture -----------------------------------------------------------------
    @staticmethod
    def sortie(analyse: AnalyseVisuelle) -> AnalyseVisuelleOut:
        r = json.loads(analyse.resultat_json)
        validation = r.get("validation") or {}
        bareme = r.get("bareme") or {}
        return AnalyseVisuelleOut(
            id=analyse.id,
            attribution_id=analyse.attribution_id,
            statut=analyse.statut,
            constats=r.get("constats", []),
            zones=r.get("zones", []),
            zones_a_verifier=r.get("zones_a_verifier", []),
            caution_fcfa=r.get("caution_versee_fcfa", "0.00"),
            retenue_proposee_fcfa=r.get("retenue_proposee_fcfa", "0.00"),
            restitution_proposee_fcfa=r.get("restitution_proposee_fcfa", "0.00"),
            retenue_validee_fcfa=validation.get("retenue_validee_fcfa"),
            version_methode=r.get("version_modele", ""),
            version_bareme=str(bareme.get("version", "")),
            bareme_fictif=bool(bareme.get("fictif", False)),
            avertissements=r.get("avertissements", []),
            historique_corrections=r.get("historique_corrections", []),
            motif_decision=r.get("motif_decision"),
            date_creation=analyse.date_creation,
            date_maj=analyse.date_maj,
        )

    def _attribution(self, user: Utilisateur, attribution_id: uuid.UUID) -> Attribution:
        attribution = self.attributions.get_detail(attribution_id)
        if attribution is None:
            raise BusinessError(404, "ATTRIBUTION_INTROUVABLE", "Attribution inconnue.")
        if user.role == Role.CONCIERGE and (
            user.campus_id is None
            or attribution.chambre.batiment.campus_id != user.campus_id
        ):
            raise BusinessError(
                403, "ACCES_REFUSE", "Cette attribution ne relève pas de votre campus."
            )
        return attribution

    def obtenir(self, user: Utilisateur, analyse_id: uuid.UUID) -> AnalyseVisuelle:
        analyse = self.db.get(AnalyseVisuelle, analyse_id)
        if analyse is None:
            raise BusinessError(404, "ANALYSE_INTROUVABLE", "Analyse inconnue.")
        self._attribution(user, analyse.attribution_id)
        return analyse

    def lister(
        self, user: Utilisateur, attribution_id: uuid.UUID
    ) -> list[AnalyseVisuelle]:
        self._attribution(user, attribution_id)
        return list(
            self.db.scalars(
                select(AnalyseVisuelle)
                .where(AnalyseVisuelle.attribution_id == attribution_id)
                .order_by(AnalyseVisuelle.date_creation.desc())
            ).all()
        )

    def lister_toutes(
        self, user: Utilisateur, statut: StatutAnalyseVisuelle | None = None
    ) -> list[AnalyseVisuelle]:
        """Analyses de toutes les attributions (écran DSG des propositions de retenue).

        Le concierge ne voit que celles de son campus (ENF-02).
        """
        requete = (
            select(AnalyseVisuelle)
            .join(Attribution, AnalyseVisuelle.attribution_id == Attribution.id)
            .order_by(AnalyseVisuelle.date_creation.desc())
        )
        if statut is not None:
            requete = requete.where(AnalyseVisuelle.statut == statut)
        if user.role == Role.CONCIERGE:
            if user.campus_id is None:
                return []
            requete = (
                requete.join(Chambre, Attribution.chambre_id == Chambre.id)
                .join(Batiment, Chambre.batiment_id == Batiment.id)
                .where(Batiment.campus_id == user.campus_id)
            )
        return list(self.db.scalars(requete).all())

    # --- analyse des photos (concierge) -------------------------------------------
    def analyser(
        self,
        concierge: Utilisateur,
        attribution_id: uuid.UUID,
        paires: list[tuple[str, bytes | None, bytes | None]],
        defauts: list[list[dict]] | None = None,
    ) -> AnalyseVisuelle:
        attribution = self._attribution(concierge, attribution_id)
        if not paires or len(paires) > MAX_PAIRES:
            raise BusinessError(
                422,
                "PAIRES_INVALIDES",
                f"Entre 1 et {MAX_PAIRES} paires de photos sont attendues.",
                champs={"paires": str(len(paires))},
            )
        if any(len(b or b"") > TAILLE_MAX_PHOTO for _, e, s in paires for b in (e, s)):
            raise BusinessError(
                422, "PHOTO_TROP_VOLUMINEUSE", "Chaque photo doit peser moins de 8 Mo."
            )
        en_cours = self.db.scalars(
            select(AnalyseVisuelle.id).where(
                AnalyseVisuelle.attribution_id == attribution.id,
                AnalyseVisuelle.statut != StatutAnalyseVisuelle.REJETEE,
            )
        ).first()
        if en_cours is not None:
            raise BusinessError(
                409,
                "ANALYSE_EXISTANTE",
                "Une analyse est déjà en cours ou validée pour cette attribution.",
                champs={"analyse_id": str(en_cours)},
            )
        module = charger_module()
        defauts = defauts or [[] for _ in paires]
        caution = self.paiements.total_caution(attribution.id)
        try:
            resultat = module.analyser_etat_des_lieux(
                [
                    module.PairePhotos(
                        zone=zone, entree=entree, sortie=sortie, defauts_preexistants=d
                    )
                    for (zone, entree, sortie), d in zip(paires, defauts, strict=True)
                ],
                f"{caution:.2f}",
            )
        except module.ErreurMetier as exc:
            raise BusinessError(
                STATUT_HTTP.get(exc.code, 422), exc.code, exc.message, champs=exc.champs
            ) from exc
        except ValueError as exc:
            raise BusinessError(422, "PHOTOS_INVALIDES", str(exc)) from exc
        analyse = AnalyseVisuelle(
            attribution_id=attribution.id,
            statut=_statut(resultat),
            resultat_json=json.dumps(resultat, ensure_ascii=False),
            auteur_id=concierge.id,
        )
        self.db.add(analyse)
        self.db.flush()
        self.audit.log(
            concierge.id, ActionAudit.CREATION, "analyse_visuelle", analyse.id,
            {
                "attribution_id": str(attribution.id),
                "paires": len(paires),
                "retenue_proposee_fcfa": resultat["retenue_proposee_fcfa"],
            },
        )
        self.db.commit()
        return analyse

    # --- corrections du concierge -------------------------------------------------
    def _corriger(
        self, user: Utilisateur, analyse_id: uuid.UUID, corrections: list[dict]
    ) -> AnalyseVisuelle:
        analyse = self.obtenir(user, analyse_id)
        if analyse.statut in (StatutAnalyseVisuelle.VALIDEE, StatutAnalyseVisuelle.REJETEE):
            raise BusinessError(
                409, "ANALYSE_CLOSE", "Cette analyse a déjà été tranchée par la DSG."
            )
        module = charger_module()
        try:
            resultat = module.appliquer_corrections(
                json.loads(analyse.resultat_json), corrections
            )
        except module.ErreurMetier as exc:
            raise BusinessError(
                STATUT_HTTP.get(exc.code, 422), exc.code, exc.message, champs=exc.champs
            ) from exc
        analyse.resultat_json = json.dumps(resultat, ensure_ascii=False)
        analyse.statut = _statut(resultat)
        analyse.date_maj = utcnow()
        self.audit.log(
            user.id, ActionAudit.MODIFICATION, "analyse_visuelle", analyse.id,
            {"corrections": corrections},
        )
        self.db.commit()
        return analyse

    def decider_constat(
        self,
        user: Utilisateur,
        analyse_id: uuid.UUID,
        constat_id: str,
        data: ConstatDecision,
    ) -> AnalyseVisuelle:
        if data.decision == "ECARTER":
            if not (data.motif or "").strip():
                raise BusinessError(
                    422, "MOTIF_REQUIS", "Un motif est requis pour écarter un constat."
                )
            correction = {
                "action": "REJETER", "constat_id": constat_id, "commentaire": data.motif,
            }
        elif data.categorie or data.gravite:
            correction = {"action": "MODIFIER", "constat_id": constat_id, "statut": "NOUVELLE"}
            if data.categorie:
                correction["type"] = data.categorie
            if data.gravite:
                correction["gravite"] = data.gravite
        else:
            correction = {"action": "CONFIRMER", "constat_id": constat_id}
        if data.decision == "CONFIRMER" and data.motif:
            correction["commentaire"] = data.motif
        return self._corriger(user, analyse_id, [correction])

    def ajouter_constat(
        self, user: Utilisateur, analyse_id: uuid.UUID, data: ConstatAjout
    ) -> AnalyseVisuelle:
        correction = {
            "action": "AJOUTER",
            "zone": data.zone,
            "type": data.categorie,
            "gravite": data.gravite,
        }
        if data.motif:
            correction["commentaire"] = data.motif
        return self._corriger(user, analyse_id, [correction])

    def verifier_zone(
        self, user: Utilisateur, analyse_id: uuid.UUID, data: ZoneVerifiee
    ) -> AnalyseVisuelle:
        correction = {"action": "VALIDER_ZONE", "zone": data.zone, "paire": data.paire}
        if data.motif:
            correction["commentaire"] = data.motif
        return self._corriger(user, analyse_id, [correction])

    def abandonner(
        self, concierge: Utilisateur, analyse_id: uuid.UUID, motif: str | None
    ) -> AnalyseVisuelle:
        """Le concierge reprend ses photos (cliché flou, mauvaise zone…).

        Possible tant que la proposition n'est pas partie à la DSG, c'est-à-dire avant
        l'état des lieux de sortie. L'analyse est close (REJETEE) et reste dans
        l'historique ; une nouvelle analyse peut alors être lancée.
        """
        analyse = self.obtenir(concierge, analyse_id)
        if analyse.statut in (StatutAnalyseVisuelle.VALIDEE, StatutAnalyseVisuelle.REJETEE):
            raise BusinessError(
                409, "ANALYSE_CLOSE", "Cette analyse a déjà été tranchée par la DSG."
            )
        if self.etats.get_by_type(analyse.attribution_id, TypeEtatDesLieux.SORTIE):
            raise BusinessError(
                409,
                "PROPOSITION_ENVOYEE",
                "La proposition est déjà partie à la DSG : les photos ne peuvent plus être reprises.",
            )
        resultat = json.loads(analyse.resultat_json)
        texte = (motif or "").strip()
        resultat["motif_decision"] = (
            f"Photos reprises par le concierge : {texte}" if texte
            else "Photos reprises par le concierge."
        )
        analyse.resultat_json = json.dumps(resultat, ensure_ascii=False)
        analyse.statut = StatutAnalyseVisuelle.REJETEE
        analyse.date_maj = utcnow()
        self.audit.log(
            concierge.id, ActionAudit.MODIFICATION, "analyse_visuelle", analyse.id,
            {"action": "ABANDON", "motif": texte or None},
        )
        self.db.commit()
        return analyse

    # --- décision du gestionnaire DSG --------------------------------------------
    def decider(
        self, gestionnaire: Utilisateur, analyse_id: uuid.UUID, data: AnalyseValidation
    ) -> AnalyseVisuelle:
        analyse = self.obtenir(gestionnaire, analyse_id)
        if analyse.statut in (StatutAnalyseVisuelle.VALIDEE, StatutAnalyseVisuelle.REJETEE):
            raise BusinessError(
                409, "ANALYSE_CLOSE", "Cette analyse a déjà été tranchée."
            )
        resultat = json.loads(analyse.resultat_json)
        if data.decision == "REJETER":
            if not (data.motif or "").strip():
                raise BusinessError(
                    422, "MOTIF_REQUIS", "Un motif est requis pour rejeter l'analyse."
                )
            resultat["motif_decision"] = data.motif.strip()
            analyse.statut = StatutAnalyseVisuelle.REJETEE
            details = {"decision": "REJETER"}
        else:
            module = charger_module()
            try:
                resultat = module.valider_retenue(
                    resultat, data.retenue_finale_fcfa, data.motif
                )
            except module.ErreurMetier as exc:
                raise BusinessError(
                    STATUT_HTTP.get(exc.code, 422), exc.code, exc.message,
                    champs=exc.champs,
                ) from exc
            resultat["motif_decision"] = (data.motif or "").strip() or None
            analyse.statut = StatutAnalyseVisuelle.VALIDEE
            retenue = resultat["validation"]["retenue_validee_fcfa"]
            # La retenue validée est reportée sur l'état des lieux de sortie (US09).
            sortie = self.etats.get_by_type(analyse.attribution_id, TypeEtatDesLieux.SORTIE)
            if sortie is not None:
                sortie.retenue_caution = Decimal(retenue)
            details = {
                "decision": "VALIDER",
                "retenue_validee_fcfa": retenue,
                "etat_des_lieux_mis_a_jour": sortie is not None,
            }
        analyse.resultat_json = json.dumps(resultat, ensure_ascii=False)
        analyse.date_maj = utcnow()
        self.audit.log(
            gestionnaire.id, ActionAudit.VALIDATION, "analyse_visuelle", analyse.id, details
        )
        self.db.commit()
        return analyse
