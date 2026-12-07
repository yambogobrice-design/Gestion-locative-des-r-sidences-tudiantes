"""Accès au portail : connexion et profil courant (ENF-01)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import Etudiant, Utilisateur
from app.schemas.auth import ConnexionRequest, MoiResponse, TokenResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Accès et profils"])


@router.post("/connexion", response_model=TokenResponse)
def connexion(body: ConnexionRequest, db: Session = Depends(get_db)):
    return AuthService(db).connexion(body.identifiant, body.mot_de_passe)


@router.get("/moi", response_model=MoiResponse)
def moi(
    user: Utilisateur = Depends(get_current_user), db: Session = Depends(get_db)
):
    etudiant = db.get(Etudiant, user.id)
    return MoiResponse(
        id=user.id,
        nom=user.nom,
        prenom=user.prenom,
        role=user.role,
        campus_id=user.campus_id,
        matricule=etudiant.matricule if etudiant else None,
        identifiant=user.identifiant,
        email=user.email,
        sexe=etudiant.sexe if etudiant else None,
        autorisation_acces_valide=(
            etudiant.autorisation_acces_valide if etudiant else None
        ),
    )
