"""Exemple de raccordement FastAPI du Passeport intelligent de chambre (US13).

À adapter dans backend/app/api/v1/ quand l'authentification (JWT, RBAC) et les
états des lieux (US09) seront en place. Les éléments marqués « À REMPLACER »
dépendent du backend : contrôle d'accès, caution versée, photos d'entrée stockées,
persistance de la proposition.

Lancement isolé pour essai (depuis le dossier ia/) :
    python -m uvicorn exemples.route_fastapi_exemple:app --reload
"""
from __future__ import annotations

import json
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from passeport_chambre import (ErreurMetier, PairePhotos, analyser_etat_des_lieux, appliquer_corrections,
                               valider_retenue)

# --- À REMPLACER : contrôle d'accès réel (JWT décodé + rôle + campus) -------------------
def exiger_role(*roles: str):
    def dependance(x_role: str = Header(default="")):
        if x_role not in roles:
            raise HTTPException(status_code=403, detail={"code": "ACCES_INTERDIT",
                                                         "message": "Profil non autorisé.", "champs": {}})
        return {"role": x_role}
    return dependance


# --- À REMPLACER : services / repositories ResiGest -------------------------------------
PROPOSITIONS: dict[UUID, dict] = {}            # en base : JSON de la proposition par attribution


def caution_versee(attribution_id: UUID) -> str:
    return "50000.00"                          # somme des paiements CAUTION de l'attribution


def enregistrer_retenue_validee(attribution_id: UUID, validation: dict) -> None:
    """etat_des_lieux (SORTIE).retenue_caution <- validation["retenue_validee_fcfa"] + journal d'audit."""


# --- Routes -------------------------------------------------------------------------------
router = APIRouter(prefix="/attributions/{attribution_id}/passeport", tags=["US13 Passeport de chambre"])

STATUT_HTTP = {"CONSTAT_INTROUVABLE": 404, "ZONE_INTROUVABLE": 404,
               "CONSTATS_A_VERIFIER": 409, "DEJA_VALIDEE": 409}


class CorpsCorrections(BaseModel):
    corrections: list[dict]


class CorpsValidation(BaseModel):
    retenue_finale_fcfa: str | None = None      # montants transmis en chaîne décimale (contrat L2)
    motif: str | None = None


@router.post("/analyse", status_code=201)
async def analyser_photos(
    attribution_id: UUID,
    zones: list[str] = Form(...),
    photos_entree: list[UploadFile] = File(...),
    photos_sortie: list[UploadFile] = File(...),
    defauts_preexistants: str = Form("[]"),
    _utilisateur=Depends(exiger_role("CONCIERGE")),
):
    """Le concierge envoie, zone par zone, la photo d'entrée et la photo de sortie.
    Un fichier vide signale une photo manquante (la zone passe alors A_VERIFIER).
    ``defauts_preexistants`` (facultatif) : liste JSON, une liste de défauts consignés par paire.
    Dans le backend, ces défauts viendront plutôt de la fiche d'entrée (US09)."""
    if not len(zones) == len(photos_entree) == len(photos_sortie):
        raise HTTPException(422, detail={"code": "PAIRES_INCOMPLETES",
                                         "message": "Une zone, une photo d'entrée et une photo de sortie par paire.",
                                         "champs": {"zones": len(zones)}})
    try:
        defauts = json.loads(defauts_preexistants) or []
    except json.JSONDecodeError:
        defauts = None
    if not isinstance(defauts, list) or (defauts and len(defauts) != len(zones)):
        raise HTTPException(422, detail={"code": "DEFAUTS_INVALIDES",
                                         "message": "defauts_preexistants : une liste JSON par paire de photos.",
                                         "champs": {"defauts_preexistants": defauts_preexistants[:200]}})
    defauts = defauts or [[] for _ in zones]
    paires = [PairePhotos(zone=z, entree=await e.read() or None, sortie=await s.read() or None,
                          defauts_preexistants=d or [])
              for z, e, s, d in zip(zones, photos_entree, photos_sortie, defauts)]
    # Calcul CPU (≈ 1 s par paire) : hors de la boucle asynchrone
    resultat = await run_in_threadpool(analyser_etat_des_lieux, paires, caution_versee(attribution_id))
    PROPOSITIONS[attribution_id] = resultat
    return resultat


@router.get("/analyse")
def lire_proposition(attribution_id: UUID,
                     _utilisateur=Depends(exiger_role("CONCIERGE", "GESTIONNAIRE_DSG"))):
    if attribution_id not in PROPOSITIONS:
        raise HTTPException(404, detail={"code": "ANALYSE_INTROUVABLE", "message": "Aucune analyse.", "champs": {}})
    return PROPOSITIONS[attribution_id]


@router.patch("/analyse")
def corriger_constats(attribution_id: UUID, corps: CorpsCorrections,
                      _utilisateur=Depends(exiger_role("CONCIERGE"))):
    resultat = appliquer_corrections(lire_proposition(attribution_id, None), corps.corrections)
    PROPOSITIONS[attribution_id] = resultat
    return resultat


@router.post("/validation")
def valider(attribution_id: UUID, corps: CorpsValidation,
            _utilisateur=Depends(exiger_role("GESTIONNAIRE_DSG"))):
    resultat = valider_retenue(lire_proposition(attribution_id, None), corps.retenue_finale_fcfa, corps.motif)
    PROPOSITIONS[attribution_id] = resultat
    enregistrer_retenue_validee(attribution_id, resultat["validation"])
    return resultat


app = FastAPI(title="ResiGest - essai US13")
app.include_router(router, prefix="/api/v1")


@app.exception_handler(ErreurMetier)
async def erreur_metier(_request: Request, exc: ErreurMetier):
    return JSONResponse(status_code=STATUT_HTTP.get(exc.code, 422), content=exc.to_dict())
