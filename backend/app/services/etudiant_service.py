"""Liste des étudiants pour le personnel, avec l'état de leur quitus semestriel."""

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Etudiant, QuitusSemestriel, Utilisateur
from app.schemas.etudiant import EtudiantOut


class EtudiantService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def lister(
        self, page: int, taille: int, recherche: str | None = None
    ) -> tuple[list[EtudiantOut], int]:
        conditions = []
        if recherche is not None and recherche.strip():
            terme = recherche.strip()
            conditions.append(
                or_(
                    Etudiant.matricule.ilike(f"%{terme}%"),
                    Utilisateur.nom.ilike(f"%{terme}%"),
                    Utilisateur.prenom.ilike(f"%{terme}%"),
                )
            )
        total = (
            self.db.scalar(
                select(func.count())
                .select_from(Etudiant)
                .join(Utilisateur, Etudiant.utilisateur_id == Utilisateur.id)
                .where(*conditions)
            )
            or 0
        )
        etudiants = self.db.scalars(
            select(Etudiant)
            .join(Utilisateur, Etudiant.utilisateur_id == Utilisateur.id)
            .options(selectinload(Etudiant.utilisateur))
            .where(*conditions)
            .order_by(Utilisateur.nom, Utilisateur.prenom)
            .offset((page - 1) * taille)
            .limit(taille)
        ).all()
        derniers: dict = {}
        if etudiants:
            quitus = self.db.scalars(
                select(QuitusSemestriel)
                .where(
                    QuitusSemestriel.etudiant_id.in_(
                        [e.utilisateur_id for e in etudiants]
                    )
                )
                .order_by(QuitusSemestriel.date_soumission)
            ).all()
            for q in quitus:
                derniers[q.etudiant_id] = q  # le plus récent l'emporte
        items = []
        for e in etudiants:
            q = derniers.get(e.utilisateur_id)
            items.append(
                EtudiantOut(
                    id=e.utilisateur_id,
                    matricule=e.matricule,
                    nom=e.utilisateur.nom,
                    prenom=e.utilisateur.prenom,
                    email=e.utilisateur.email,
                    sexe=e.sexe,
                    annee_academique=e.annee_academique,
                    autorisation_acces_valide=e.autorisation_acces_valide,
                    quitus_statut=q.statut if q else None,
                    quitus_reference=q.reference_versement if q else None,
                    quitus_semestre=q.semestre if q else None,
                )
            )
        return items, total
