"""Tests des demandes de logement (US02, US03)."""

from app.models.enums import Role
from tests.utils import (
    ANNEE,
    creer_campus,
    creer_etudiant,
    creer_utilisateur,
    headers,
)


def _deposer(client, etudiant, campus, annee=ANNEE):
    return client.post(
        "/api/v1/demandes",
        json={
            "annee_universitaire": annee,
            "campus_id": str(campus.id),
            "type_chambre_souhaite": "SIMPLE",
            "avec_caution": True,
        },
        headers=headers(etudiant),
    )


def test_depot_sans_autorisation_403(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1", autorisation=False)
    r = _deposer(client, etudiant, campus)
    assert r.status_code == 403
    assert r.json()["code"] == "ACCES_LOGEMENT_NON_AUTORISE"


def test_depot_reussi_201(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    r = _deposer(client, etudiant, campus)
    assert r.status_code == 201
    corps = r.json()
    assert corps["reference_suivi"].startswith("DEM-2026-")
    assert corps["statut"] == "EN_ATTENTE"


def test_demande_active_409(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    assert _deposer(client, etudiant, campus).status_code == 201
    r = _deposer(client, etudiant, campus)
    assert r.status_code == 409
    assert r.json()["code"] == "DEMANDE_ACTIVE"


def test_annee_invalide_422(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    r = _deposer(client, etudiant, campus, annee="2026-2028")
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION"


def test_liste_mes_demandes(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    _deposer(client, etudiant, campus)
    r = client.get("/api/v1/demandes/miennes", headers=headers(etudiant))
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_validation_par_gestionnaire(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    demande_id = _deposer(client, etudiant, campus).json()["id"]
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.patch(
        f"/api/v1/demandes/{demande_id}/statut",
        json={"statut": "VALIDEE"},
        headers=headers(gestion),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "VALIDEE"


def test_rejet_sans_motif_422(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    demande_id = _deposer(client, etudiant, campus).json()["id"]
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.patch(
        f"/api/v1/demandes/{demande_id}/statut",
        json={"statut": "REJETEE"},
        headers=headers(gestion),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "MOTIF_REQUIS"


def test_transition_invalide_409(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    demande_id = _deposer(client, etudiant, campus).json()["id"]
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    client.patch(
        f"/api/v1/demandes/{demande_id}/statut",
        json={"statut": "VALIDEE"},
        headers=headers(gestion),
    )
    r = client.patch(
        f"/api/v1/demandes/{demande_id}/statut",
        json={"statut": "REJETEE", "motif": "dossier incomplet"},
        headers=headers(gestion),
    )
    assert r.status_code == 409
    assert r.json()["code"] == "TRANSITION_INVALIDE"


def test_etudiant_interdit_sur_liste_generale(client, db):
    etudiant = creer_etudiant(db, "etu1")
    r = client.get("/api/v1/demandes", headers=headers(etudiant))
    assert r.status_code == 403
