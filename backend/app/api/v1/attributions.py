"""Attributions de chambres (US03) et liste pour le constat (US09)."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.attribution import AttributionCreate, AttributionCreeeOut, AttributionOut
from app.schemas.common import Page
from app.services.attribution_service import AttributionService

router = APIRouter(prefix="/attributions", tags=["Attributions"])


@router.post("", response_model=AttributionCreeeOut, status_code=201)
def attribuer_chambre(
    body: AttributionCreate,
    user: Utilisateur = Depends(require_roles(Role.GESTIONNAIRE_DSG)),
    db: Session = Depends(get_db),
):
    attribution, demande, chambre = AttributionService(db).attribuer(
        user,
        body.demande_id,
        body.chambre_id,
        derogation_mixite=body.derogation_mixite,
        derogation_type=body.derogation_type,
        date_sortie_prevue=body.date_sortie_prevue,
        autorise_par=body.autorise_par,
    )
    return AttributionCreeeOut(
        id=attribution.id,
        demande_id=attribution.demande_id,
        chambre_id=attribution.chambre_id,
        date_attribution=attribution.date_attribution,
        statut_demande=demande.statut.value,
        places_disponibles=chambre.places_disponibles,
    )


@router.get("", response_model=Page[AttributionOut])
def lister_attributions(
    campus_id: uuid.UUID | None = Query(None),
    actives: bool | None = Query(None),
    chambre_id: uuid.UUID | None = Query(None),
    page: int = Query(1, ge=1),
    taille: int = Query(20, ge=1, le=100),
    user: Utilisateur = Depends(
        require_roles(Role.GESTIONNAIRE_DSG, Role.CONCIERGE)
    ),
    db: Session = Depends(get_db),
):
    items, total = AttributionService(db).lister(
        user, campus_id, actives, chambre_id, page, taille
    )
    return Page[AttributionOut](
        items=[
            AttributionOut(
                id=a.id,
                demande_id=a.demande_id,
                chambre_id=a.chambre_id,
                date_attribution=a.date_attribution,
                active=a.active,
                cles_remises=a.cles_remises,
                campus_id=a.chambre.batiment.campus_id,
                batiment_code=a.chambre.batiment.code,
                chambre_numero=a.chambre.numero,
                etudiant_id=a.demande.etudiant_id,
                etudiant_nom=a.demande.etudiant.utilisateur.nom,
                etudiant_prenom=a.demande.etudiant.utilisateur.prenom,
                matricule=a.demande.etudiant.matricule,
                reference_suivi=a.demande.reference_suivi,
                date_sortie_prevue=a.date_sortie_prevue,
                sortie_constatee=a.sortie_constatee,
            )
            for a in items
        ],
        page=page,
        taille=taille,
        total=total,
    )
