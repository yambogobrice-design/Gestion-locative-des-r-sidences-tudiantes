"""Passeport intelligent de chambre (US13) : analyse des photos et retenue sur caution."""

import json
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.exceptions import BusinessError
from app.models import Utilisateur
from app.models.enums import Role, StatutAnalyseVisuelle
from app.schemas.analyse_visuelle import (
    AnalyseAbandon,
    AnalyseValidation,
    AnalyseVisuelleOut,
    ConstatAjout,
    ConstatDecision,
    ZoneVerifiee,
)
from app.services.analyse_visuelle_service import AnalyseVisuelleService

router = APIRouter(tags=["Passeport de chambre (US13)"])

LECTEURS = (Role.CONCIERGE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG)


@router.post(
    "/attributions/{attribution_id}/analyses-visuelles",
    response_model=AnalyseVisuelleOut,
    status_code=201,
)
async def analyser_photos(
    attribution_id: uuid.UUID,
    zones: list[str] = Form(...),
    photos_entree: list[UploadFile] = File(...),
    photos_sortie: list[UploadFile] = File(...),
    defauts_preexistants: str = Form("[]"),
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    """Une zone, une photo d'entrée et une photo de sortie par paire ; un fichier vide
    signale une photo manquante (la zone passe alors « à vérifier »)."""
    if not len(zones) == len(photos_entree) == len(photos_sortie):
        raise BusinessError(
            422,
            "PAIRES_INCOMPLETES",
            "Une zone, une photo d'entrée et une photo de sortie par paire.",
            champs={"zones": str(len(zones))},
        )
    try:
        defauts = json.loads(defauts_preexistants) or []
    except json.JSONDecodeError:
        defauts = None
    if not isinstance(defauts, list) or (defauts and len(defauts) != len(zones)):
        raise BusinessError(
            422,
            "DEFAUTS_INVALIDES",
            "defauts_preexistants : une liste JSON par paire de photos.",
        )
    paires = [
        (zone, (await entree.read()) or None, (await sortie.read()) or None)
        for zone, entree, sortie in zip(zones, photos_entree, photos_sortie, strict=True)
    ]
    service = AnalyseVisuelleService(db)
    # Calcul d'image (environ une seconde par paire) hors de la boucle asynchrone.
    analyse = await run_in_threadpool(
        service.analyser, user, attribution_id, paires, defauts or None
    )
    return service.sortie(analyse)


@router.get(
    "/attributions/{attribution_id}/analyses-visuelles",
    response_model=list[AnalyseVisuelleOut],
)
def lister_analyses(
    attribution_id: uuid.UUID,
    user: Utilisateur = Depends(require_roles(*LECTEURS)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return [service.sortie(a) for a in service.lister(user, attribution_id)]


@router.get("/analyses-visuelles", response_model=list[AnalyseVisuelleOut])
def lister_toutes_analyses(
    statut: StatutAnalyseVisuelle | None = Query(None),
    user: Utilisateur = Depends(require_roles(*LECTEURS)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return [service.sortie(a) for a in service.lister_toutes(user, statut)]


@router.get("/analyses-visuelles/{analyse_id}", response_model=AnalyseVisuelleOut)
def lire_analyse(
    analyse_id: uuid.UUID,
    user: Utilisateur = Depends(require_roles(*LECTEURS)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return service.sortie(service.obtenir(user, analyse_id))


@router.patch(
    "/analyses-visuelles/{analyse_id}/constats/{constat_id}",
    response_model=AnalyseVisuelleOut,
)
def corriger_constat(
    analyse_id: uuid.UUID,
    constat_id: str,
    body: ConstatDecision,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return service.sortie(service.decider_constat(user, analyse_id, constat_id, body))


@router.post(
    "/analyses-visuelles/{analyse_id}/constats",
    response_model=AnalyseVisuelleOut,
    status_code=201,
)
def ajouter_constat(
    analyse_id: uuid.UUID,
    body: ConstatAjout,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return service.sortie(service.ajouter_constat(user, analyse_id, body))


@router.post(
    "/analyses-visuelles/{analyse_id}/zones-verifiees",
    response_model=AnalyseVisuelleOut,
)
def verifier_zone(
    analyse_id: uuid.UUID,
    body: ZoneVerifiee,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return service.sortie(service.verifier_zone(user, analyse_id, body))


@router.post(
    "/analyses-visuelles/{analyse_id}/abandon", response_model=AnalyseVisuelleOut
)
def abandonner_analyse(
    analyse_id: uuid.UUID,
    body: AnalyseAbandon,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    """Le concierge reprend ses photos avant d'envoyer la proposition à la DSG."""
    service = AnalyseVisuelleService(db)
    return service.sortie(service.abandonner(user, analyse_id, body.motif))


@router.post(
    "/analyses-visuelles/{analyse_id}/validation", response_model=AnalyseVisuelleOut
)
def decider_analyse(
    analyse_id: uuid.UUID,
    body: AnalyseValidation,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    service = AnalyseVisuelleService(db)
    return service.sortie(service.decider(user, analyse_id, body))
