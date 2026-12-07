"""Parcours complet US02→US12 : dépôt, annulation, preuve de paiement,
validation comptable, attribution, réception concierge, photos et clés,
avec notifications sur le tableau de bord de la DSG."""

import uuid

from app.models import Notification, Paiement, QuitusSemestriel
from app.models.enums import StatutDemande, StatutQuitusSemestriel
from tests.utils import (
    ANNEE,
    MDP,
    creer_attribution,
    creer_batiment,
    creer_campus,
    creer_chambre,
    creer_demande,
    creer_etudiant,
    creer_utilisateur,
    headers,
)

from app.models.enums import Role  # noqa: E402


def _notifications(db, utilisateur_id: uuid.UUID) -> list[Notification]:
    return (
        db.query(Notification)
        .filter(Notification.destinataire_id == utilisateur_id)
        .all()
    )


def _connexion(client, identifiant: str):
    return client.post(
        "/api/v1/auth/connexion",
        json={"identifiant": identifiant, "mot_de_passe": MDP},
    ).json()["access_token"]


def _entetes(jeton: str) -> dict:
    return {"Authorization": f"Bearer {jeton}"}


# --- Dépôt et annulation ---------------------------------------------------------------


def test_depot_puis_annulation_par_etudiant(client, db):
    campus = creer_campus(db)
    _ = creer_batiment(db, campus)
    etudiant = creer_etudiant(db, "etudiantx", matricule="2026-1001", sexe="M")
    gestion = creer_utilisateur(db, "gestionx", Role.GESTIONNAIRE_DSG)
    jeton = _connexion(client, "etudiantx")

    r = client.post(
        "/api/v1/demandes",
        json={
            "annee_universitaire": ANNEE,
            "campus_id": str(campus.id),
            "type_chambre_souhaite": "SIMPLE",
            "avec_caution": True,
        },
        headers=_entetes(jeton),
    )
    assert r.status_code == 201, r.json()
    demande_id = r.json()["id"]
    # La DSG est notifiée du dépôt.
    assert any(n.type == "DEMANDE" for n in _notifications(db, gestion.id))

    # L'étudiant annule sa demande.
    r = client.post(
        f"/api/v1/demandes/{demande_id}/annulation",
        json={"motif": "Changement de projet"},
        headers=_entetes(jeton),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["statut"] == "ANNULEE"
    # La DSG est notifiée de l'annulation.
    assert any(
        "annulée" in n.message.lower() for n in _notifications(db, gestion.id)
    )

    # Une annulation ne peut pas être réitérée ni portée par un tiers.
    r = client.post(
        f"/api/v1/demandes/{demande_id}/annulation", json={}, headers=_entetes(jeton)
    )
    assert r.status_code == 409
    autre = creer_etudiant(db, "etudianty", matricule="2026-1002", sexe="M")
    jeton_autre = _connexion(client, "etudianty")
    r = client.post(
        f"/api/v1/demandes/{demande_id}/annulation",
        json={},
        headers=_entetes(jeton_autre),
    )
    assert r.status_code == 403
    assert autre.id != etudiant.id

    # Une nouvelle demande reste possible après annulation (index actif libéré).
    r = client.post(
        "/api/v1/demandes",
        json={
            "annee_universitaire": ANNEE,
            "campus_id": str(campus.id),
            "type_chambre_souhaite": "SIMPLE",
            "avec_caution": True,
        },
        headers=_entetes(jeton),
    )
    assert r.status_code == 201, r.json()

    # Une demande validée ne peut plus être annulée (par son propriétaire).
    demande2 = creer_demande(
        db, autre, campus, statut=StatutDemande.VALIDEE, reference="DEM-2026-000777"
    )
    r = client.post(
        f"/api/v1/demandes/{demande2.id}/annulation",
        json={},
        headers=_entetes(jeton_autre),
    )
    assert r.status_code == 409


# --- Preuve de paiement et validation comptable ----------------------------------------


def test_preuve_paiement_et_validation_comptable(client, db):
    campus = creer_campus(db)
    _ = creer_batiment(db, campus)
    etudiant = creer_etudiant(db, "etudiantp", matricule="2026-2001", sexe="M")
    compta = creer_utilisateur(db, "comptap", Role.COMPTABLE)
    gestion = creer_utilisateur(db, "gestionp", Role.GESTIONNAIRE_DSG)

    jeton_etudiant = _connexion(client, "etudiantp")
    jeton_compta = _connexion(client, "comptap")

    # L'étudiant déclare son quitus (sans quitus prévalidé : fabrication manuelle).
    db.query(QuitusSemestriel).delete()
    db.commit()
    r = client.post(
        "/api/v1/quitus-semestriels",
        json={
            "semestre": f"{ANNEE}-S1",
            "montant_declare": "250000.00",
            "reference_versement": "VIR-TEST-42",
        },
        headers=_entetes(jeton_etudiant),
    )
    assert r.status_code == 201, r.json()
    quitus_id = r.json()["id"]
    # La comptabilité est notifiée.
    assert any(n.type == "QUITUS" for n in _notifications(db, compta.id))

    # L'étudiant joint la photo de sa preuve de versement.
    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus_id}/preuve-paiement",
        files={"fichier": ("recu.jpg", b"fake-jpeg-bytes", "image/jpeg")},
        headers=_entetes(jeton_etudiant),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["preuve_disponible"] is True

    # Le comptable et l'étudiant peuvent la consulter.
    for jeton in (jeton_compta, jeton_etudiant):
        r = client.get(
            f"/api/v1/quitus-semestriels/{quitus_id}/preuve-paiement",
            headers=_entetes(jeton),
        )
        assert r.status_code == 200
        assert r.content == b"fake-jpeg-bytes"

    # Le comptable valide sur la base de la photo : un paiement est créé.
    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus_id}/validation",
        json={"decision": "VALIDER"},
        headers=_entetes(jeton_compta),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["statut"] == "VALIDE"
    paiement_id = r.json()["paiement_id"]
    paiement = db.get(Paiement, uuid.UUID(paiement_id))
    assert paiement is not None
    assert paiement.reference_paiement == "VIR-TEST-42"
    assert float(paiement.montant) == 250000.00

    # La DSG est notifiée (dossier finançable) et l'étudiant aussi.
    assert any(n.type == "PAIEMENT" for n in _notifications(db, gestion.id))
    assert any(n.type == "QUITUS" for n in _notifications(db, etudiant.id))

    # L'étudiant peut télécharger son reçu PDF.
    r = client.get(
        f"/api/v1/paiements/{paiement_id}/recu", headers=_entetes(jeton_etudiant)
    )
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"

    # Un tiers ne peut pas lire la preuve.
    autre = creer_etudiant(db, "etudiantq", matricule="2026-2002", sexe="M")
    jeton_autre = _connexion(client, "etudiantq")
    r = client.get(
        f"/api/v1/quitus-semestriels/{quitus_id}/preuve-paiement",
        headers=_entetes(jeton_autre),
    )
    assert r.status_code == 403


def test_validation_comptable_refus_sans_motif(client, db):
    etudiant = creer_etudiant(db, "etudiantr", matricule="2026-3001", sexe="M")
    compta = creer_utilisateur(db, "comptar", Role.COMPTABLE)
    jeton_etudiant = _connexion(client, "etudiantr")
    jeton_compta = _connexion(client, "comptar")
    db.query(QuitusSemestriel).delete()
    db.commit()
    r = client.post(
        "/api/v1/quitus-semestriels",
        json={
            "semestre": f"{ANNEE}-S1",
            "montant_declare": "250000.00",
            "reference_versement": "VIR-TEST-43",
        },
        headers=_entetes(jeton_etudiant),
    )
    quitus_id = r.json()["id"]
    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus_id}/validation",
        json={"decision": "REFUSER"},
        headers=_entetes(jeton_compta),
    )
    assert r.status_code == 422
    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus_id}/validation",
        json={"decision": "REFUSER", "motif": "Versement partiel retrouvé."},
        headers=_entetes(jeton_compta),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "REFUSE"


# --- Réception du dossier par le concierge, photos et clés -----------------------------


def test_concierge_reception_photos_et_cles(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    gestion = creer_utilisateur(db, "gestionc", Role.GESTIONNAIRE_DSG)
    concierge = creer_utilisateur(db, "conciergec", Role.CONCIERGE, campus=campus)
    etudiant = creer_etudiant(db, "etudiantc", matricule="2026-4001", sexe="M")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.ATTRIBUEE)
    attribution = creer_attribution(db, demande, chambre)

    jeton_gestion = _connexion(client, "gestionc")
    jeton_concierge = _connexion(client, "conciergec")

    # Le concierge réceptionne et valide le dossier.
    r = client.post(
        f"/api/v1/attributions/{attribution.id}/validation-dossier",
        json={},
        headers=_entetes(jeton_concierge),
    )
    assert r.status_code == 200, r.json()
    assert r.json()["dossier_valide"] is True
    # La DSG est notifiée.
    assert any(
        n.type == "DOSSIER" for n in _notifications(db, gestion.id)
    )
    # Une seconde validation est refusée.
    r = client.post(
        f"/api/v1/attributions/{attribution.id}/validation-dossier",
        json={},
        headers=_entetes(jeton_concierge),
    )
    assert r.status_code == 409

    # Le concierge téléverse les photos d'entrée.
    r = client.post(
        f"/api/v1/attributions/{attribution.id}/photos-entree",
        files=[
            ("photos", ("entree1.jpg", b"photo-1", "image/jpeg")),
            ("photos", ("entree2.jpg", b"photo-2", "image/jpeg")),
        ],
        headers=_entetes(jeton_concierge),
    )
    assert r.status_code == 201, r.json()
    assert len(r.json()) == 2
    nom = r.json()[0]["nom"]

    # Le concierge et la DSG peuvent les lister et les voir.
    for jeton in (jeton_concierge, jeton_gestion):
        r = client.get(
            f"/api/v1/attributions/{attribution.id}/photos-entree",
            headers=_entetes(jeton),
        )
        assert r.status_code == 200
        assert len(r.json()) == 2
        r = client.get(
            f"/api/v1/attributions/{attribution.id}/photos-entree/{nom}",
            headers=_entetes(jeton),
        )
        assert r.status_code == 200

    # L'état des lieux d'entrée remet les clés et notifie la DSG.
    r = client.post(
        f"/api/v1/attributions/{attribution.id}/etats-des-lieux",
        json={"type": "ENTREE", "date_constat": "2026-12-07T09:00:00"},
        headers=_entetes(jeton_concierge),
    )
    assert r.status_code == 201, r.json()
    assert any(n.type == "CLES" for n in _notifications(db, gestion.id))


# --- Recherche -------------------------------------------------------------------------


def test_recherche_demandes_et_etudiants(client, db):
    campus = creer_campus(db)
    _ = creer_batiment(db, campus)
    gestion = creer_utilisateur(db, "gestionz", Role.GESTIONNAIRE_DSG)
    etudiant = creer_etudiant(
        db, "etudiantz", matricule="2026-5001", nom="KABORE", prenom="Awa", sexe="F"
    )
    creer_demande(db, etudiant, campus, reference="DEM-2026-000999")
    jeton = _connexion(client, "gestionz")

    for terme, attendu in [("KABORE", 1), ("2026-5001", 1), ("DEM-2026-000999", 1), ("inconnu", 0)]:
        r = client.get(
            f"/api/v1/demandes?recherche={terme}", headers=_entetes(jeton)
        )
        assert r.status_code == 200
        assert r.json()["total"] == attendu, terme

    r = client.get("/api/v1/etudiants?recherche=KABORE", headers=_entetes(jeton))
    assert r.status_code == 200
    assert r.json()["total"] == 1
    r = client.get("/api/v1/etudiants?recherche=zzz", headers=_entetes(jeton))
    assert r.json()["total"] == 0
