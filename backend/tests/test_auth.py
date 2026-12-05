"""Tests : authenticité, RBAC et profil courant (ENF-01/02)."""

from app.models.enums import Role
from tests.utils import MDP, creer_etudiant, creer_utilisateur, headers


def test_connexion_reussie(client, db):
    creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.post(
        "/api/v1/auth/connexion",
        json={"identifiant": "gestion", "mot_de_passe": MDP},
    )
    assert r.status_code == 200
    corps = r.json()
    assert corps["token_type"] == "bearer"
    assert corps["profil"] == "GESTIONNAIRE_DSG"
    assert corps["access_token"]


def test_connexion_identifiants_invalides(client, db):
    creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.post(
        "/api/v1/auth/connexion",
        json={"identifiant": "gestion", "mot_de_passe": "mauvais"},
    )
    assert r.status_code == 401
    assert r.json()["code"] == "IDENTIFIANTS_INVALIDES"


def test_moi_sans_jeton(client):
    r = client.get("/api/v1/auth/moi")
    assert r.status_code == 401
    assert r.json()["code"] == "JETON_ABSENT"


def test_moi_avec_jeton(client, db):
    user = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = client.get("/api/v1/auth/moi", headers=headers(user))
    assert r.status_code == 200
    assert r.json()["role"] == "COMPTABLE"


def test_moi_etudiant_avec_matricule(client, db):
    user = creer_etudiant(db, "etu1", matricule="2026-0042")
    r = client.get("/api/v1/auth/moi", headers=headers(user))
    assert r.status_code == 200
    assert r.json()["matricule"] == "2026-0042"


def test_profil_non_autorise_403(client, db):
    etudiant = creer_etudiant(db, "etu1")
    r = client.get("/api/v1/chambres", headers=headers(etudiant))
    assert r.status_code == 403
    assert r.json()["code"] == "ACCES_REFUSE"
