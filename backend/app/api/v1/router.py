"""Regroupement des routes de l'API v1 (contrat L2 §4.1)."""

from fastapi import APIRouter

from app.api.v1 import (
    analyses_visuelles,
    attestations,
    attributions,
    auth,
    chambres,
    demandes,
    etats,
    etudiants,
    notifications,
    paiements,
    quitus,
    quitus_semestriels,
    referentiel,
    scores,
    tableau,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(referentiel.router)
api_router.include_router(chambres.router)
api_router.include_router(demandes.router)
api_router.include_router(attributions.router)
api_router.include_router(etats.router)
api_router.include_router(analyses_visuelles.router)
api_router.include_router(paiements.router)
api_router.include_router(attestations.router)
api_router.include_router(quitus.router)
api_router.include_router(quitus_semestriels.router)
api_router.include_router(etudiants.router)
api_router.include_router(tableau.router)
api_router.include_router(scores.router)
api_router.include_router(notifications.router)
