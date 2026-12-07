"""Attributions de chambres (US03) et liste pour le constat (US09)."""

import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Utilisateur
from app.models.enums import Role
from app.schemas.attribution import (
    AttributionCreate,
    AttributionCreeeOut,
    AttributionOut,
    PhotoEntreeOut,
)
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
        require_roles(Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG, Role.CONCIERGE)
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
                dossier_valide=a.dossier_valide,
                campus_id=a.chambre.batiment.campus_id,
                batiment_code=a.chambre.batiment.code,
                chambre_numero=a.chambre.numero,
                etudiant_id=a.demande.etudiant_id,
                etudiant_nom=a.demande.etudiant.utilisateur.nom,
                etudiant_prenom=a.demande.etudiant.utilisateur.prenom,
                matricule=a.demande.etudiant.matricule,
                reference_suivi=a.demande.reference_suivi,
                date_sortie_prevue=a.date_sortie_prevue,
                date_entree_effective=a.date_entree_effective,
                sortie_constatee=a.sortie_constatee,
            )
            for a in items
        ],
        page=page,
        taille=taille,
        total=total,
    )


@router.post("/{attribution_id}/validation-dossier", response_model=AttributionOut)
def valider_dossier(
    attribution_id: uuid.UUID,
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    """Le concierge réceptionne et valide le dossier transmis par la DSG."""
    a = AttributionService(db).valider_dossier(user, attribution_id)
    return AttributionOut(
        id=a.id,
        demande_id=a.demande_id,
        chambre_id=a.chambre_id,
        date_attribution=a.date_attribution,
        active=a.active,
        cles_remises=a.cles_remises,
        dossier_valide=a.dossier_valide,
        campus_id=a.chambre.batiment.campus_id,
        batiment_code=a.chambre.batiment.code,
        chambre_numero=a.chambre.numero,
        etudiant_id=a.demande.etudiant_id,
        etudiant_nom=a.demande.etudiant.utilisateur.nom,
        etudiant_prenom=a.demande.etudiant.utilisateur.prenom,
        matricule=a.demande.etudiant.matricule,
        reference_suivi=a.demande.reference_suivi,
        date_sortie_prevue=a.date_sortie_prevue,
        date_entree_effective=a.date_entree_effective,
        sortie_constatee=a.sortie_constatee,
    )


@router.post(
    "/{attribution_id}/photos-entree", response_model=list[PhotoEntreeOut], status_code=201
)
async def ajouter_photos_entree(
    attribution_id: uuid.UUID,
    photos: list[UploadFile] = File(...),
    user: Utilisateur = Depends(require_roles(Role.CONCIERGE)),
    db: Session = Depends(get_db),
):
    """Le concierge téléverse les photos d'entrée (état de la chambre)."""
    fichiers = [(p.filename or f"photo-{i}.jpg", await p.read()) for i, p in enumerate(photos)]
    service = AttributionService(db)
    noms = service.ajouter_photos_entree(user, attribution_id, fichiers)
    return [
        PhotoEntreeOut(
            nom=nom,
            url=f"/api/v1/attributions/{attribution_id}/photos-entree/{nom}",
        )
        for nom in noms
    ]


@router.get("/{attribution_id}/photos-entree", response_model=list[PhotoEntreeOut])
def lister_photos_entree(
    attribution_id: uuid.UUID,
    user: Utilisateur = Depends(
        require_roles(Role.CONCIERGE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG)
    ),
    db: Session = Depends(get_db),
):
    noms = AttributionService(db).lister_photos_entree(user, attribution_id)
    return [
        PhotoEntreeOut(
            nom=nom,
            url=f"/api/v1/attributions/{attribution_id}/photos-entree/{nom}",
        )
        for nom in noms
    ]


@router.get("/{attribution_id}/photos-entree/{nom}")
def voir_photo_entree(
    attribution_id: uuid.UUID,
    nom: str,
    user: Utilisateur = Depends(
        require_roles(Role.CONCIERGE, Role.GESTIONNAIRE_DSG, Role.RESPONSABLE_DSG)
    ),
    db: Session = Depends(get_db),
):
    chemin = AttributionService(db).obtenir_photo_entree(user, attribution_id, nom)
    return FileResponse(chemin, media_type="image/jpeg", filename=nom)
