"""Passeport intelligent de chambre (US13) branché sur le module ia/passeport_chambre.

Les photos sont des scènes de synthèse du module IA : aucune photo réelle (ENF-02).
"""

import importlib
from types import SimpleNamespace

import cv2
import pytest

from app.models.enums import Role
from app.services import analyse_visuelle_service
from tests.utils import ANNEE, creer_utilisateur, headers, parcours_attribution

synthetique = None


@pytest.fixture(scope="module", autouse=True)
def _module_ia():
    global synthetique
    analyse_visuelle_service.charger_module()
    synthetique = importlib.import_module("passeport_chambre.synthetique")


def _png(image) -> bytes:
    ok, tampon = cv2.imencode(".png", image)
    assert ok
    return tampon.tobytes()


def _envoyer(client, user, attribution_id, paires):
    """paires : liste de (zone, photo d'entrée, photo de sortie) en octets."""
    return client.post(
        f"/api/v1/attributions/{attribution_id}/analyses-visuelles",
        data={"zones": [z for z, _, _ in paires]},
        files=[("photos_entree", (f"e{i}.png", e, "image/png")) for i, (_, e, _) in enumerate(paires)]
        + [("photos_sortie", (f"s{i}.png", s, "image/png")) for i, (_, _, s) in enumerate(paires)],
        headers=headers(user),
    )


def _verser_caution(client, db, p):
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = client.post(
        "/api/v1/paiements",
        json={
            "etudiant_id": str(p["etudiant"].id),
            "attribution_id": str(p["attribution"].id),
            "type": "CAUTION",
            "montant": "50000.00",
            "periode_concernee": f"{ANNEE}-S1",
            "date_versement": "2026-10-01",
            "reference_paiement": "VIR-CAUTION-1",
        },
        headers=headers(compta),
    )
    assert r.status_code == 201


def test_parcours_complet_jusqu_a_la_retenue_validee(client, db):
    p = parcours_attribution(db)
    _verser_caution(client, db, p)
    r = client.post(
        f"/api/v1/attributions/{p['attribution'].id}/etats-des-lieux",
        json={"type": "SORTIE", "date_constat": "2027-06-30T10:00:00"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 201
    attributions = client.get("/api/v1/attributions", headers=headers(p["gestion"])).json()
    assert attributions["items"][0]["sortie_constatee"] is True

    zone = synthetique.generer_zone(102, nouvelles=[("trou_casse", (0.45, 0.5), 1.0)])
    paire = zone["paires"][0]
    r = _envoyer(
        client, p["concierge"], p["attribution"].id,
        [("mur_lit", _png(paire["entree"]), _png(paire["sortie"]))],
    )
    assert r.status_code == 201, r.json()
    analyse = r.json()
    assert analyse["statut"] in ("PROPOSEE", "A_VERIFIER")
    assert analyse["caution_fcfa"] == "50000.00"
    assert analyse["version_methode"]
    assert analyse["constats"], "la dégradation ajoutée doit être relevée"
    constat = analyse["constats"][0]

    # Lecture par le gestionnaire, et liste par attribution
    r = client.get(f"/api/v1/analyses-visuelles/{analyse['id']}", headers=headers(p["gestion"]))
    assert r.status_code == 200
    r = client.get(
        f"/api/v1/attributions/{p['attribution'].id}/analyses-visuelles",
        headers=headers(p["gestion"]),
    )
    assert [a["id"] for a in r.json()] == [analyse["id"]]
    # Liste de toutes les analyses (écran DSG des propositions de retenue)
    r = client.get("/api/v1/analyses-visuelles", headers=headers(p["gestion"]))
    assert [a["id"] for a in r.json()] == [analyse["id"]]
    r = client.get("/api/v1/analyses-visuelles?statut=VALIDEE", headers=headers(p["gestion"]))
    assert r.json() == []
    autre = parcours_attribution(db, suffixe="b")
    r = client.get("/api/v1/analyses-visuelles", headers=headers(autre["concierge"]))
    assert r.json() == [], "un concierge ne voit pas les analyses d'un autre campus"

    # Le concierge confirme le constat en précisant sa gravité
    url_constat = f"/api/v1/analyses-visuelles/{analyse['id']}/constats/{constat['id']}"
    r = client.patch(url_constat, json={"decision": "ECARTER"}, headers=headers(p["concierge"]))
    assert r.status_code == 422
    assert r.json()["code"] == "MOTIF_REQUIS"
    r = client.patch(
        url_constat,
        json={"decision": "CONFIRMER", "categorie": "trou_casse", "gravite": "MOYENNE"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 200
    corrige = r.json()
    assert corrige["statut"] == "PROPOSEE"
    assert corrige["constats"][0]["statut"] == "NOUVELLE"
    assert corrige["historique_corrections"][-1]["action"] == "MODIFIER"
    retenue = corrige["retenue_proposee_fcfa"]
    assert retenue != "0.00"

    r = client.patch(
        f"/api/v1/analyses-visuelles/{analyse['id']}/constats/inconnu-99",
        json={"decision": "CONFIRMER"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 404

    # Seul le gestionnaire DSG valide ; la retenue part sur l'état des lieux de sortie
    url_validation = f"/api/v1/analyses-visuelles/{analyse['id']}/validation"
    assert client.post(
        url_validation, json={"decision": "VALIDER"}, headers=headers(p["concierge"])
    ).status_code == 403
    r = client.post(url_validation, json={"decision": "VALIDER"}, headers=headers(p["gestion"]))
    assert r.status_code == 200
    assert r.json()["statut"] == "VALIDEE"
    assert r.json()["retenue_validee_fcfa"] == retenue

    etats = client.get(
        f"/api/v1/attributions/{p['attribution'].id}/etats-des-lieux?type=SORTIE",
        headers=headers(p["gestion"]),
    ).json()
    assert etats[0]["retenue_caution"] == retenue

    # Analyse tranchée : plus de correction ni de nouvelle analyse
    r = client.patch(url_constat, json={"decision": "CONFIRMER"}, headers=headers(p["concierge"]))
    assert r.status_code == 409
    r = _envoyer(
        client, p["concierge"], p["attribution"].id,
        [("mur_lit", _png(paire["entree"]), _png(paire["sortie"]))],
    )
    assert r.status_code == 409
    assert r.json()["code"] == "ANALYSE_EXISTANTE"


def test_photo_manquante_puis_rejet_par_la_dsg(client, db):
    p = parcours_attribution(db)
    zone = synthetique.generer_zone(101)
    entree = _png(zone["paires"][0]["entree"])

    r = _envoyer(client, p["concierge"], p["attribution"].id, [("porte", entree, b"")])
    assert r.status_code == 201, r.json()
    analyse = r.json()
    assert analyse["statut"] == "A_VERIFIER"
    assert analyse["zones_a_verifier"][0]["zone"] == "porte"

    url_validation = f"/api/v1/analyses-visuelles/{analyse['id']}/validation"
    r = client.post(url_validation, json={"decision": "VALIDER"}, headers=headers(p["gestion"]))
    assert r.status_code == 409
    assert r.json()["code"] == "CONSTATS_A_VERIFIER"

    # Le concierge contrôle la zone sur place et ajoute ce qu'il a vu
    r = client.post(
        f"/api/v1/analyses-visuelles/{analyse['id']}/zones-verifiees",
        json={"zone": "porte", "paire": 0, "motif": "Porte contrôlée sur place."},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "PROPOSEE"
    r = client.post(
        f"/api/v1/analyses-visuelles/{analyse['id']}/constats",
        json={"zone": "porte", "categorie": "rayure_fissure", "gravite": "LEGERE"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 201
    assert r.json()["constats"][-1]["source"] == "CONCIERGE"

    r = client.post(url_validation, json={"decision": "REJETER"}, headers=headers(p["gestion"]))
    assert r.status_code == 422
    r = client.post(
        url_validation,
        json={"decision": "REJETER", "motif": "Photos à reprendre en plein jour."},
        headers=headers(p["gestion"]),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "REJETEE"
    assert r.json()["motif_decision"] == "Photos à reprendre en plein jour."

    # Après un rejet, une nouvelle analyse est possible
    r = _envoyer(client, p["concierge"], p["attribution"].id, [("porte", entree, b"")])
    assert r.status_code == 201


def test_reprise_des_photos_par_le_concierge(client, db):
    p = parcours_attribution(db)
    zone = synthetique.generer_zone(103)
    paire = [("porte", _png(zone["paires"][0]["entree"]), _png(zone["paires"][0]["sortie"]))]
    analyse = _envoyer(client, p["concierge"], p["attribution"].id, paire).json()
    url = f"/api/v1/analyses-visuelles/{analyse['id']}/abandon"

    # Réservé au concierge
    assert client.post(url, json={}, headers=headers(p["gestion"])).status_code == 403
    r = client.post(url, json={"motif": "Photo de sortie floue."}, headers=headers(p["concierge"]))
    assert r.status_code == 200
    assert r.json()["statut"] == "REJETEE"
    assert r.json()["motif_decision"] == "Photos reprises par le concierge : Photo de sortie floue."
    assert client.post(url, json={}, headers=headers(p["concierge"])).status_code == 409

    # Nouvelle analyse possible ; une fois la proposition envoyée, plus de reprise
    nouvelle = _envoyer(client, p["concierge"], p["attribution"].id, paire)
    assert nouvelle.status_code == 201
    r = client.post(
        f"/api/v1/attributions/{p['attribution'].id}/etats-des-lieux",
        json={"type": "SORTIE", "date_constat": "2027-06-30T10:00:00"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 201
    r = client.post(
        f"/api/v1/analyses-visuelles/{nouvelle.json()['id']}/abandon",
        json={},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 409
    assert r.json()["code"] == "PROPOSITION_ENVOYEE"


def test_droits_et_erreurs(client, db, monkeypatch):
    p = parcours_attribution(db, "a")
    autre = parcours_attribution(db, "b")
    photo = _png(synthetique.generer_zone(101)["paires"][0]["entree"])

    # Concierge d'un autre campus, gestionnaire, attribution inconnue
    r = _envoyer(client, autre["concierge"], p["attribution"].id, [("porte", photo, photo)])
    assert r.status_code == 403
    r = _envoyer(client, p["gestion"], p["attribution"].id, [("porte", photo, photo)])
    assert r.status_code == 403
    r = _envoyer(
        client, p["concierge"], "00000000-0000-0000-0000-000000000000",
        [("porte", photo, photo)],
    )
    assert r.status_code == 404

    # Paires incomplètes
    r = client.post(
        f"/api/v1/attributions/{p['attribution'].id}/analyses-visuelles",
        data={"zones": ["porte", "fenetre"]},
        files=[("photos_entree", ("e.png", photo, "image/png")),
               ("photos_sortie", ("s.png", photo, "image/png"))],
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "PAIRES_INCOMPLETES"

    r = client.get(
        "/api/v1/analyses-visuelles/00000000-0000-0000-0000-000000000000",
        headers=headers(p["gestion"]),
    )
    assert r.status_code == 404

    # Module IA absent du serveur : 503 explicite
    def introuvable(_nom):
        raise ImportError("passeport_chambre")

    monkeypatch.setattr(
        analyse_visuelle_service, "importlib", SimpleNamespace(import_module=introuvable)
    )
    r = _envoyer(client, p["concierge"], p["attribution"].id, [("porte", photo, photo)])
    assert r.status_code == 503
    assert r.json()["code"] == "MODULE_IA_INDISPONIBLE"
