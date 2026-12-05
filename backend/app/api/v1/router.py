"""Regroupement des routes de l'API v1 (contrat L2 §4.1)."""

from fastapi import APIRouter

from app.api.v1 import (
    attestations,
    attributions,
    auth,
    chambres,
    demandes,
    etats,
    paiements,
    quitus,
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
api_router.include_router(paiements.router)
api_router.include_router(attestations.router)
api_router.include_router(quitus.router)
api_router.include_router(tableau.router)
api_router.include_router(scores.router)
