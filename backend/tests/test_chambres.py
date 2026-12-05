"""Tests des chambres (US01)."""

from app.models.enums import Role, TypeChambre
from tests.utils import (
    creer_batiment,
    creer_campus,
    creer_chambre,
    creer_utilisateur,
    headers,
)


def _contexte(db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    return campus, batiment, gestion


def _poster(client, gestion, batiment, numero="101", type_chambre="SIMPLE", capacite=1):
    return client.post(
        "/api/v1/chambres",
        json={
            "batiment_id": str(batiment.id),
            "numero": numero,
            "type_chambre": type_chambre,
            "capacite": capacite,
            "loyer_mensuel": "30000.00",
        },
        headers=headers(gestion),
    )


def test_creation_chambre(client, db):
    _, batiment, gestion = _contexte(db)
    r = _poster(client, gestion, batiment)
    assert r.status_code == 201
    corps = r.json()
    assert corps["statut"] == "LIBRE"
    assert corps["places_disponibles"] == 1
    assert corps["loyer_mensuel"] == "30000.00"


def test_numero_duplique_409(client, db):
    _, batiment, gestion = _contexte(db)
    assert _poster(client, gestion, batiment).status_code == 201
    r = _poster(client, gestion, batiment)
    assert r.status_code == 409
    assert r.json()["code"] == "NUMERO_CHAMBRE_DEJA_UTILISE"


def test_capacite_incompatible_422(client, db):
    _, batiment, gestion = _contexte(db)
    r = _poster(client, gestion, batiment, type_chambre="SIMPLE", capacite=2)
    assert r.status_code == 422
    assert r.json()["code"] == "CAPACITE_INCOMPATIBLE"


def test_liste_avec_filtre_disponible(client, db):
    campus, batiment, gestion = _contexte(db)
    _poster(client, gestion, batiment)
    _poster(client, gestion, batiment, numero="102", type_chambre="DOUBLE", capacite=2)
    r = client.get(
        "/api/v1/chambres",
        params={"campus_id": str(campus.id), "disponible": "true"},
        headers=headers(gestion),
    )
    assert r.status_code == 200
    corps = r.json()
    assert corps["total"] == 2
    assert corps["taille"] == 20


def test_batiment_inconnu_404(client, db):
    from uuid import uuid4

    _, _, gestion = _contexte(db)
    r = client.post(
        "/api/v1/chambres",
        json={
            "batiment_id": str(uuid4()),
            "numero": "101",
            "type_chambre": "SIMPLE",
            "capacite": 1,
            "loyer_mensuel": "30000.00",
        },
        headers=headers(gestion),
    )
    assert r.status_code == 404
    assert r.json()["code"] == "BATIMENT_INTROUVABLE"
