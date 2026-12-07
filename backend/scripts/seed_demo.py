"""Jeu de démonstration fictif ResiGest (aucune donnée réelle, ENF-02).

Crée le schéma et insère le campus pilote, les bâtiments, des chambres,
les comptes des profils et quelques parcours (demande, attribution,
échéances, impayé, caution) pour tester les écrans.

Lancement (depuis backend/) :
    python -m scripts.seed_demo
"""

from datetime import date, datetime, timedelta, timezone

from app import models  # noqa: F401  (enregistre les modèles)
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.enums import (
    GenreBatiment,
    Role,
    StatutDemande,
    TypeChambre,
    TypePaiement,
)
from app.services.echeances import montant_semestriel, periodes_pour

MOT_DE_PASSE = "Password123!"


def _utilisateur(db, identifiant, nom, prenom, role, campus=None):
    from app.models import Utilisateur

    user = Utilisateur(
        identifiant=identifiant,
        nom=nom,
        prenom=prenom,
        email=f"{identifiant}@example.org",
        mot_de_passe_hash=hash_password(MOT_DE_PASSE),
        role=role,
        campus_id=campus.id if campus else None,
    )
    db.add(user)
    return user


def _etudiant(db, user, matricule, autorisation=True):
    from app.models import Etudiant

    db.add(
        Etudiant(
            utilisateur_id=user.id,
            matricule=matricule,
            annee_academique="2026-2027",
            autorisation_acces_valide=autorisation,
        )
    )


def main() -> None:
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        if db.query(__import__("app.models", fromlist=["Campus"]).Campus).count() > 0:
            print("La base contient déjà des données : seed ignoré.")
            return

        from app.models import (
            Attribution,
            Batiment,
            Campus,
            Chambre,
            DemandeLogement,
            EcheanceLoyer,
            Paiement,
        )

        campus = Campus(
            nom="Ouagadougou", localisation="Rue de la Science, Ouagadougou"
        )
        db.add(campus)
        db.flush()

        batiments = []
        for code, genre in [("B2", GenreBatiment.MASCULIN), ("B3", GenreBatiment.MASCULIN),
                            ("B4", GenreBatiment.MASCULIN), ("B5", GenreBatiment.MASCULIN),
                            ("B10", GenreBatiment.FEMININ), ("B11", GenreBatiment.FEMININ)]:
            batiment = Batiment(campus_id=campus.id, code=code, genre_habituel=genre)
            db.add(batiment)
            db.flush()
            batiments.append(batiment)

        chambres = []
        for batiment in batiments:
            for numero, type_chambre, loyer in [
                ("101", TypeChambre.SIMPLE, 30000),
                ("102", TypeChambre.SIMPLE, 30000),
                ("103", TypeChambre.DOUBLE, 45000),
                ("104", TypeChambre.DOUBLE, 45000),
            ]:
                chambre = Chambre(
                    batiment_id=batiment.id,
                    numero=numero,
                    type_chambre=type_chambre,
                    capacite=1 if type_chambre == TypeChambre.SIMPLE else 2,
                    places_disponibles=1 if type_chambre == TypeChambre.SIMPLE else 2,
                    loyer_mensuel=loyer,
                )
                db.add(chambre)
                db.flush()
                chambres.append(chambre)

        gestion = _utilisateur(db, "gestion", "KABORE", "Idrissa", Role.GESTIONNAIRE_DSG)
        respo = _utilisateur(db, "respo", "OUEDRAOGO", "Salif", Role.RESPONSABLE_DSG)
        compta = _utilisateur(db, "compta", "SAWADOGO", "Aline", Role.COMPTABLE)
        concierge = _utilisateur(db, "concierge", "ZONGO", "Boukary", Role.CONCIERGE, campus)

        etudiant1 = _utilisateur(db, "etudiant1", "SOME", "Awa", Role.ETUDIANT)
        etudiant2 = _utilisateur(db, "etudiant2", "TRAORE", "Moussa", Role.ETUDIANT)
        etudiant3 = _utilisateur(db, "etudiant3", "NIKIEMA", "Fatou", Role.ETUDIANT)
        db.flush()
        _etudiant(db, etudiant1, "2026-0001")
        _etudiant(db, etudiant2, "2026-0002")
        _etudiant(db, etudiant3, "2026-0003")

        # Parcours 1 : demande en attente (étudiant 1).
        db.add(
            DemandeLogement(
                reference_suivi="DEM-2026-000001",
                etudiant_id=etudiant1.id,
                campus_id=campus.id,
                annee_universitaire="2026-2027",
                type_chambre_souhaite=TypeChambre.SIMPLE,
                avec_caution=True,
                statut=StatutDemande.EN_ATTENTE,
                date_depot=datetime.now(timezone.utc).replace(tzinfo=None),
            )
        )

        # Parcours 2 : étudiant 2 attribué avec un impayé de démonstration.
        demande2 = DemandeLogement(
            reference_suivi="DEM-2026-000002",
            etudiant_id=etudiant2.id,
            campus_id=campus.id,
            annee_universitaire="2026-2027",
            type_chambre_souhaite=TypeChambre.SIMPLE,
            avec_caution=True,
            statut=StatutDemande.ATTRIBUEE,
            date_depot=datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(days=90),
        )
        db.add(demande2)
        db.flush()
        chambre2 = chambres[0]  # B2-101
        chambre2.places_disponibles -= 1
        attribution2 = Attribution(
            demande_id=demande2.id,
            chambre_id=chambre2.id,
            date_attribution=datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(days=90),
        )
        db.add(attribution2)
        db.flush()
        periode_s1, date_s1 = periodes_pour("2026-2027")[0]
        db.add(
            EcheanceLoyer(
                attribution_id=attribution2.id,
                periode_concernee=periode_s1,
                date_echeance=date.today() - timedelta(days=45),  # échue → impayé
                montant_du=montant_semestriel(chambre2.loyer_mensuel),
            )
        )
        db.add(
            Paiement(
                reference_paiement="VIR-BF-0001",
                numero_recu="RECU-2026-000001",
                etudiant_id=etudiant2.id,
                attribution_id=attribution2.id,
                type=TypePaiement.CAUTION,
                montant=60000,
                periode_concernee=periode_s1,
                date_versement=date.today() - timedelta(days=90),
            )
        )

        # Parcours 3 : étudiant 3 attribué et à jour de loyer.
        demande3 = DemandeLogement(
            reference_suivi="DEM-2026-000003",
            etudiant_id=etudiant3.id,
            campus_id=campus.id,
            annee_universitaire="2026-2027",
            type_chambre_souhaite=TypeChambre.DOUBLE,
            avec_caution=False,
            statut=StatutDemande.ATTRIBUEE,
            date_depot=datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(days=120),
        )
        db.add(demande3)
        db.flush()
        chambre3 = chambres[2]  # B2-103 double
        chambre3.places_disponibles -= 1
        attribution3 = Attribution(
            demande_id=demande3.id,
            chambre_id=chambre3.id,
            date_attribution=datetime.now(timezone.utc).replace(tzinfo=None)
            - timedelta(days=120),
        )
        db.add(attribution3)
        db.flush()
        db.add(
            EcheanceLoyer(
                attribution_id=attribution3.id,
                periode_concernee=periode_s1,
                date_echeance=date.today() - timedelta(days=45),
                montant_du=montant_semestriel(chambre3.loyer_mensuel),
            )
        )
        db.add(
            Paiement(
                reference_paiement="VIR-BF-0002",
                numero_recu="RECU-2026-000002",
                etudiant_id=etudiant3.id,
                attribution_id=attribution3.id,
                echeance_id=None,
                type=TypePaiement.LOYER,
                montant=montant_semestriel(chambre3.loyer_mensuel),
                periode_concernee=periode_s1,
                date_versement=date.today() - timedelta(days=50),
            )
        )
        db.flush()
        echeance3 = (
            db.query(EcheanceLoyer)
            .filter_by(attribution_id=attribution3.id)
            .first()
        )
        db.query(Paiement).filter_by(reference_paiement="VIR-BF-0002").update(
            {"echeance_id": echeance3.id}
        )

        db.commit()
        print("Seed terminé. Comptes de démonstration (mot de passe commun) :")
        for identifiant, role in [
            ("gestion", "GESTIONNAIRE_DSG"),
            ("respo", "RESPONSABLE_DSG"),
            ("compta", "COMPTABLE"),
            ("concierge", "CONCIERGE"),
            ("etudiant1", "ETUDIANT"),
            ("etudiant2", "ETUDIANT"),
            ("etudiant3", "ETUDIANT"),
        ]:
            print(f"  - {identifiant} / {MOT_DE_PASSE} ({role})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
