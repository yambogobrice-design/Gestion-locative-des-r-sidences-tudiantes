"""Jeu de démonstration fictif ResiGest (aucune donnée réelle, ENF-02).

Crée le schéma et insère le campus pilote, les bâtiments, des chambres,
les comptes des profils et des parcours couvrant chaque écran : quitus
semestriels (validé, en attente, absent), demandes à chaque étape
d'instruction, attributions avec impayé, caution versée et clés remises
(passeport de chambre US13), chambre en maintenance.

Lancement (depuis backend/) :
    python -m scripts.seed_demo
"""

from datetime import date, datetime, timedelta, timezone

from app import models  # noqa: F401  (enregistre les modèles)
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.enums import (
    GenreBatiment,
    Role,
    StatutDemande,
    StatutQuitusSemestriel,
    TypeChambre,
    TypeEtatDesLieux,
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


def _etudiant(db, user, matricule, sexe, autorisation=True):
    from app.models import Etudiant

    db.add(
        Etudiant(
            utilisateur_id=user.id,
            matricule=matricule,
            annee_academique="2026-2027",
            autorisation_acces_valide=autorisation,
            sexe=sexe,
        )
    )


def _quitus(db, user, reference, statut, jours=60):
    """Quitus du premier semestre déclaré par l'étudiant (US06)."""
    from app.models import QuitusSemestriel

    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(
        QuitusSemestriel(
            etudiant_id=user.id,
            semestre="2026-2027-S1",
            montant_declare=600000,  # versement semestriel attendu (fictif)
            reference_versement=reference,
            statut=statut,
            date_soumission=maintenant - timedelta(days=jours),
            date_decision=(
                None
                if statut == StatutQuitusSemestriel.EN_ATTENTE
                else maintenant - timedelta(days=jours - 2)
            ),
        )
    )


def _demande(db, reference, user, campus, type_chambre, statut, jours, motif=None):
    from app.models import DemandeLogement

    maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
    demande = DemandeLogement(
        reference_suivi=reference,
        etudiant_id=user.id,
        campus_id=campus.id,
        annee_universitaire="2026-2027",
        type_chambre_souhaite=type_chambre,
        avec_caution=True,
        statut=statut,
        motif=motif,
        date_depot=maintenant - timedelta(days=jours),
        date_decision=(
            None if statut == StatutDemande.EN_ATTENTE else maintenant - timedelta(days=jours - 2)
        ),
    )
    db.add(demande)
    return demande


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
            EtatDesLieux,
            Notification,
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
            # Loyers mensuels fictifs : 75 000 FCFA (simple) et 48 000 FCFA (place en
            # chambre double) par semestre, comme les écrans du frontend.
            for numero, type_chambre, loyer in [
                ("101", TypeChambre.SIMPLE, 12500),
                ("102", TypeChambre.SIMPLE, 12500),
                ("103", TypeChambre.DOUBLE, 8000),
                ("104", TypeChambre.DOUBLE, 8000),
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
        _utilisateur(db, "respo", "OUEDRAOGO", "Salif", Role.RESPONSABLE_DSG)
        compta = _utilisateur(db, "compta", "SAWADOGO", "Aline", Role.COMPTABLE)
        concierge = _utilisateur(db, "concierge", "ZONGO", "Boukary", Role.CONCIERGE, campus)

        etudiant1 = _utilisateur(db, "etudiant1", "SOME", "Awa", Role.ETUDIANT)
        etudiant2 = _utilisateur(db, "etudiant2", "TRAORE", "Moussa", Role.ETUDIANT)
        etudiant3 = _utilisateur(db, "etudiant3", "NIKIEMA", "Fatou", Role.ETUDIANT)
        etudiant4 = _utilisateur(db, "etudiant4", "ILBOUDO", "Rokia", Role.ETUDIANT)
        etudiant5 = _utilisateur(db, "etudiant5", "DIALLO", "Ibrahim", Role.ETUDIANT)
        etudiant6 = _utilisateur(db, "etudiant6", "KONATE", "Salif", Role.ETUDIANT)
        etudiant7 = _utilisateur(db, "etudiant7", "COMPAORE", "Mariam", Role.ETUDIANT)
        etudiant8 = _utilisateur(db, "etudiant8", "ZOUNGRANA", "Boris", Role.ETUDIANT)
        db.flush()
        _etudiant(db, etudiant1, "2026-0001", "F")
        _etudiant(db, etudiant2, "2026-0002", "M")
        _etudiant(db, etudiant3, "2026-0003", "F")
        _etudiant(db, etudiant4, "2026-0004", "F")
        # etudiant5 : sans quitus au départ — il déposera après validation par la compta.
        _etudiant(db, etudiant5, "2026-0005", "M")
        _etudiant(db, etudiant6, "2026-0006", "M")
        _etudiant(db, etudiant7, "2026-0007", "F")
        _etudiant(db, etudiant8, "2026-0008", "M")
        db.flush()

        # Quitus du semestre (US06, US12) : condition du dépôt de demande (US02).
        # etudiant4 attend la décision du comptable, etudiant5 n'a rien déposé.
        for user, reference in [
            (etudiant1, "VIR-BOA-778120"),
            (etudiant2, "VIR-CORIS-55102"),
            (etudiant3, "VIR-ECO-33041"),
            (etudiant6, "VIR-BOA-778121"),
            (etudiant7, "VIR-SGBF-90412"),
            (etudiant8, "VIR-UBA-11873"),
        ]:
            _quitus(db, user, reference, StatutQuitusSemestriel.VALIDE)
        _quitus(db, etudiant4, "VIR-BOA-778199", StatutQuitusSemestriel.EN_ATTENTE, jours=3)

        # Chambre retirée de l'attribution pour travaux.
        chambres[11].en_maintenance = True  # B4-104

        # Demandes aux différentes étapes de l'instruction (écrans DSG).
        _demande(db, "DEM-2026-000004", etudiant6, campus, TypeChambre.DOUBLE,
                 StatutDemande.EN_INSTRUCTION, 8)
        _demande(db, "DEM-2026-000005", etudiant7, campus, TypeChambre.SIMPLE,
                 StatutDemande.LISTE_ATTENTE, 12,
                 motif="Plus de chambre simple libre dans les bâtiments filles.")
        _demande(db, "DEM-2026-000006", etudiant8, campus, TypeChambre.SIMPLE,
                 StatutDemande.VALIDEE, 10)

        # Parcours 1 : demande en attente (étudiant 1).
        demande1 = DemandeLogement(
            reference_suivi="DEM-2026-000001",
            etudiant_id=etudiant1.id,
            campus_id=campus.id,
            annee_universitaire="2026-2027",
            type_chambre_souhaite=TypeChambre.SIMPLE,
            avec_caution=True,
            statut=StatutDemande.EN_ATTENTE,
            date_depot=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(demande1)

        # Parcours 2 : étudiant 2 attribué, caution versée et clés remises, avec un
        # impayé de loyer. Sa sortie permet de dérouler le passeport de chambre (US13).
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
                montant=50000,
                periode_concernee=periode_s1,
                date_versement=date.today() - timedelta(days=90),
            )
        )

        attribution2.cles_remises = True
        attribution2.dossier_valide = True
        attribution2.date_entree_effective = date.today() - timedelta(days=88)
        db.add(
            EtatDesLieux(
                attribution_id=attribution2.id,
                type=TypeEtatDesLieux.ENTREE,
                date_constat=datetime.now(timezone.utc).replace(tzinfo=None)
                - timedelta(days=88),
                observations="Chambre propre, peinture en bon état.",
            )
        )

        # Parcours 3 : étudiante 3 attribuée (bâtiment filles) et à jour de loyer.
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
        chambre3 = chambres[18]  # B10-103 double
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

        # Notifications du tableau de bord (cloche) : événements du parcours.
        db.flush()
        maintenant = datetime.now(timezone.utc).replace(tzinfo=None)
        db.add_all(
            [
                Notification(
                    destinataire_id=gestion.id,
                    type="DEMANDE",
                    message="Nouvelle demande de Awa SOME (DEM-2026-000001).",
                    entite_id=demande1.id,
                    cree_le=maintenant,
                ),
                Notification(
                    destinataire_id=gestion.id,
                    type="CLES",
                    message="Clés remises à Moussa TRAORE pour la chambre B2-101.",
                    entite_id=attribution2.id,
                    lu=True,
                    cree_le=maintenant,
                ),
                Notification(
                    destinataire_id=concierge.id,
                    type="DOSSIER",
                    message="Nouveau dossier à traiter : Fatou NIKIEMA → chambre B10-103.",
                    entite_id=attribution3.id,
                    cree_le=maintenant,
                ),
                Notification(
                    destinataire_id=compta.id,
                    type="QUITUS",
                    message="Nouveau quitus de Rokia ILBOUDO (VIR-BOA-778199) à rapprocher.",
                    entite_id=None,
                    cree_le=maintenant,
                ),
            ]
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
            ("etudiant4", "ETUDIANT, quitus en attente"),
            ("etudiant5", "ETUDIANT, sans quitus"),
            ("etudiant6 à etudiant8", "ETUDIANT"),
        ]:
            print(f"  - {identifiant} / {MOT_DE_PASSE} ({role})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
