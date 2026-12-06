"""Tableau de bord d'occupation et d'impayés (US05)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import Batiment, Chambre, DemandeLogement
from app.models.enums import StatutDemande
from app.repositories.campus import CampusRepository
from app.repositories.echeance import EcheanceRepository


class TableauService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.campus = CampusRepository(db)
        self.echeances = EcheanceRepository(db)

    def tableau(
        self, campus_id: uuid.UUID, au: date, page: int, taille: int
    ) -> dict:
        """Indicateurs d'occupation et impayés d'un campus (US05)."""
        if self.campus.get(campus_id) is None:
            raise BusinessError(404, "CAMPUS_INTROUVABLE", "Campus inconnu.")

        stats = (
            self.db.execute(
                select(
                    func.coalesce(func.sum(Chambre.capacite), 0),
                    func.coalesce(func.sum(Chambre.places_disponibles), 0),
                )
                .select_from(Chambre)
                .join(Batiment, Chambre.batiment_id == Batiment.id)
                .where(Batiment.campus_id == campus_id)
            )
        ).one()
        capacite = int(stats[0])
        places_libres = int(stats[1])
        places_allouees = capacite - places_libres
        taux = round(places_allouees / capacite * 100, 2) if capacite else 0.0

        par_batiment = []
        for batiment_id, code, cap, libres in self.db.execute(
            select(
                Batiment.id,
                Batiment.code,
                func.coalesce(func.sum(Chambre.capacite), 0),
                func.coalesce(func.sum(Chambre.places_disponibles), 0),
            )
            .join(Chambre, Chambre.batiment_id == Batiment.id)
            .where(Batiment.campus_id == campus_id)
            .group_by(Batiment.id, Batiment.code)
            .order_by(Batiment.code)
        ):
            par_batiment.append(
                {
                    "batiment_id": batiment_id,
                    "code": code,
                    "capacite": int(cap),
                    "places_allouees": int(cap) - int(libres),
                    "places_libres": int(libres),
                }
            )

        demandes_en_attente = (
            self.db.scalar(
                select(func.count())
                .select_from(DemandeLogement)
                .where(
                    DemandeLogement.campus_id == campus_id,
                    DemandeLogement.statut == StatutDemande.EN_ATTENTE,
                )
            )
            or 0
        )

        impayees = self.echeances.impayees(campus_id, au)
        impayees.sort(key=lambda item: item[1], reverse=True)
        montant_total = sum((solde for _, solde in impayees), Decimal("0.00"))
        total = len(impayees)
        detail = impayees[(page - 1) * taille : (page - 1) * taille + taille]
        items = []
        for echeance, solde in detail:
            attribution = echeance.attribution
            etudiant = attribution.demande.etudiant
            items.append(
                {
                    "etudiant_id": etudiant.utilisateur_id,
                    "matricule": etudiant.matricule,
                    "nom": etudiant.utilisateur.nom,
                    "prenom": etudiant.utilisateur.prenom,
                    "batiment": attribution.chambre.batiment.code,
                    "chambre": attribution.chambre.numero,
                    "periode_concernee": echeance.periode_concernee,
                    "date_echeance": echeance.date_echeance,
                    "montant_du": echeance.montant_du,
                    "solde": solde,
                }
            )

        return {
            "campus_id": campus_id,
            "capacite": capacite,
            "places_allouees": places_allouees,
            "places_libres": places_libres,
            "taux_allocation": taux,
            "par_batiment": par_batiment,
            "demandes_en_attente": demandes_en_attente,
            "impayes": {
                "compte": total,
                "montant_total": montant_total,
                "detail": {
                    "items": items,
                    "page": page,
                    "taille": taille,
                    "total": total,
                },
            },
        }
