"""Tests du tableau de bord (US05) et des scores (US13)."""

from app.models.enums import Role
from tests.utils import (
    creer_campus,
    creer_utilisateur,
    headers,
    parcours_attribution,
)


def test_tableau_de_bord_200(client, db):
    ctx = parcours_attribution(db, echeance_echue=True)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.get(
        "/api/v1/tableau-de-bord",
        params={"campus_id": str(ctx["campus"].id)},
        headers=headers(gestion),
    )
    assert r.status_code == 200
    corps = r.json()
    assert corps["capacite"] == 1
    assert corps["places_allouees"] == 1
    assert corps["places_libres"] == 0
    assert corps["taux_allocation"] == 100.0
    assert corps["impayes"]["compte"] == 1
    assert corps["impayes"]["montant_total"] == "180000.00"
    assert corps["impayes"]["detail"]["items"][0]["matricule"].startswith("2026-")
    assert corps["par_batiment"][0]["code"] == "B2"


def test_tableau_responsable_autorise(client, db):
    ctx = parcours_attribution(db)
    respo = creer_utilisateur(db, "respo", Role.RESPONSABLE_DSG)
    r = client.get(
        "/api/v1/tableau-de-bord",
        params={"campus_id": str(ctx["campus"].id)},
        headers=headers(respo),
    )
    assert r.status_code == 200


def test_tableau_etudiant_403(client, db):
    ctx = parcours_attribution(db)
    r = client.get(
        "/api/v1/tableau-de-bord",
        params={"campus_id": str(ctx["campus"].id)},
        headers=headers(ctx["etudiant"]),
    )
    assert r.status_code == 403


def test_campus_inconnu_404(client, db):
    from uuid import uuid4

    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = client.get(
        "/api/v1/tableau-de-bord",
        params={"campus_id": str(uuid4())},
        headers=headers(gestion),
    )
    assert r.status_code == 404
    assert r.json()["code"] == "CAMPUS_INTROUVABLE"


def test_scores_sans_modele_503(client, db):
    campus = creer_campus(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = client.get(
        "/api/v1/scores-risque",
        params={"campus": str(campus.id)},
        headers=headers(compta),
    )
    assert r.status_code == 503
    assert r.json()["code"] == "MODELE_INDISPONIBLE"


def test_scores_etudiant_interdit_403(client, db):
    campus = creer_campus(db)
    ctx = parcours_attribution(db)
    r = client.get(
        "/api/v1/scores-risque",
        params={"campus": str(campus.id)},
        headers=headers(ctx["etudiant"]),
    )
    assert r.status_code == 403
