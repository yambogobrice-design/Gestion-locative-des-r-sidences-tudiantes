"""Gestion des chambres (US01)."""

import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions import BusinessError
from app.models import Chambre, Utilisateur
from app.models.enums import ActionAudit, StatutChambre, TypeChambre
from app.repositories.campus import BatimentRepository
from app.repositories.chambre import ChambreRepository
from app.schemas.chambre import ChambreCreate
from app.services.audit_service import AuditService


class ChambreService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.chambres = ChambreRepository(db)
        self.batiments = BatimentRepository(db)
        self.audit = AuditService(db)

    def creer(self, auteur: Utilisateur, data: ChambreCreate) -> Chambre:
        """Enregistre une chambre ; le numéro doit être unique dans le bâtiment."""
        if self.batiments.get(data.batiment_id) is None:
            raise BusinessError(404, "BATIMENT_INTROUVABLE", "Bâtiment inconnu.")
        if data.type_chambre == TypeChambre.SIMPLE and data.capacite != 1:
            raise BusinessError(
                422, "CAPACITE_INCOMPATIBLE", "Une chambre simple a une capacité de 1."
            )
        if data.type_chambre == TypeChambre.DOUBLE and data.capacite != 2:
            raise BusinessError(
                422, "CAPACITE_INCOMPATIBLE", "Une chambre double a une capacité de 2."
            )
        if self.chambres.get_by_numero(data.batiment_id, data.numero) is not None:
            raise BusinessError(
                409,
                "NUMERO_CHAMBRE_DEJA_UTILISE",
                "Ce numéro de chambre existe déjà dans ce bâtiment.",
                champs={"numero": data.numero},
            )
        chambre = Chambre(
            batiment_id=data.batiment_id,
            numero=data.numero,
            type_chambre=data.type_chambre,
            capacite=data.capacite,
            places_disponibles=data.capacite,
            loyer_mensuel=data.loyer_mensuel,
            statut=StatutChambre.LIBRE,
        )
        self.db.add(chambre)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessError(
                409,
                "NUMERO_CHAMBRE_DEJA_UTILISE",
                "Ce numéro de chambre existe déjà dans ce bâtiment.",
            ) from exc
        self.audit.log(
            auteur.id, ActionAudit.CREATION, "chambre", chambre.id,
            {"batiment_id": str(data.batiment_id), "numero": data.numero},
        )
        self.db.commit()
        return chambre

    def basculer_maintenance(
        self, auteur: Utilisateur, chambre_id: uuid.UUID, en_maintenance: bool
    ) -> Chambre:
        """Retire une chambre libre de l'attribution, ou la remet en service."""
        chambre = self.chambres.get(chambre_id)
        if chambre is None:
            raise BusinessError(404, "CHAMBRE_INTROUVABLE", "Chambre inconnue.")
        if en_maintenance and chambre.places_disponibles < chambre.capacite:
            raise BusinessError(
                409,
                "CHAMBRE_OCCUPEE",
                "Une chambre occupée ne peut pas passer en maintenance.",
            )
        chambre.en_maintenance = en_maintenance
        self.audit.log(
            auteur.id, ActionAudit.MODIFICATION, "chambre", chambre.id,
            {"en_maintenance": en_maintenance},
        )
        self.db.commit()
        return chambre

    def lister(
        self,
        campus_id: uuid.UUID | None,
        batiment_id: uuid.UUID | None,
        type_chambre: TypeChambre | None,
        disponible: bool | None,
        page: int,
        taille: int,
    ):
        return self.chambres.list(
            campus_id, batiment_id, type_chambre, disponible, page, taille
        )
