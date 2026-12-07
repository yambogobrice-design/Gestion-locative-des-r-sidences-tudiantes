"""Quitus de début de semestre (US06, US12) et verrou du dépôt de demande (US02)."""

from app.models.enums import Role
from tests.utils import (
    ANNEE,
    creer_campus,
    creer_etudiant,
    creer_utilisateur,
    headers,
)

SEMESTRE = f"{ANNEE}-S1"


def _soumettre(client, etudiant, reference="VIR-778120", semestre=SEMESTRE):
    return client.post(
        "/api/v1/quitus-semestriels",
        json={
            "semestre": semestre,
            "montant_declare": "250000.00",
            "reference_versement": reference,
        },
        headers=headers(etudiant),
    )


def _deposer(client, etudiant, campus):
    return client.post(
        "/api/v1/demandes",
        json={
            "annee_universitaire": ANNEE,
            "campus_id": str(campus.id),
            "type_chambre_souhaite": "SIMPLE",
            "avec_caution": True,
        },
        headers=headers(etudiant),
    )


def test_parcours_quitus_puis_depot(client, db):
    campus = creer_campus(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    etudiant = creer_etudiant(db, "etu1", quitus_valide=False)

    # Sans quitus : dépôt refusé
    r = _deposer(client, etudiant, campus)
    assert r.status_code == 409
    assert r.json()["code"] == "QUITUS_NON_VALIDE"

    r = _soumettre(client, etudiant, reference="vir-778120")
    assert r.status_code == 201
    quitus = r.json()
    assert quitus["statut"] == "EN_ATTENTE"
    assert quitus["reference_versement"] == "VIR-778120"
    assert quitus["montant_declare"] == "250000.00"

    # Quitus en attente : dépôt toujours refusé, avec un message dédié
    r = _deposer(client, etudiant, campus)
    assert r.status_code == 409
    assert r.json()["code"] == "QUITUS_EN_ATTENTE"

    # Le comptable voit le quitus avec l'identité de l'étudiant
    r = client.get(
        "/api/v1/quitus-semestriels?statut=EN_ATTENTE", headers=headers(compta)
    )
    assert r.status_code == 200
    assert r.json()["total"] == 1
    assert r.json()["items"][0]["matricule"] == "2026-0999"

    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus['id']}/validation",
        json={"decision": "VALIDER"},
        headers=headers(compta),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "VALIDE"
    assert r.json()["date_decision"] is not None

    r = _deposer(client, etudiant, campus)
    assert r.status_code == 201


def test_doublon_et_reference_deja_utilisee(client, db):
    etudiant = creer_etudiant(db, "etu1", quitus_valide=False)
    autre = creer_etudiant(db, "etu2", matricule="2026-0998", quitus_valide=False)
    assert _soumettre(client, etudiant).status_code == 201

    r = _soumettre(client, etudiant, reference="VIR-AUTRE")
    assert r.status_code == 409
    assert r.json()["code"] == "QUITUS_DEJA_SOUMIS"

    r = _soumettre(client, autre)
    assert r.status_code == 409
    assert r.json()["code"] == "REFERENCE_DEJA_UTILISEE"


def test_refus_exige_un_motif_et_autorise_une_nouvelle_soumission(client, db):
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    etudiant = creer_etudiant(db, "etu1", quitus_valide=False)
    quitus_id = _soumettre(client, etudiant).json()["id"]
    url = f"/api/v1/quitus-semestriels/{quitus_id}/validation"

    r = client.post(url, json={"decision": "REFUSER"}, headers=headers(compta))
    assert r.status_code == 422
    assert r.json()["code"] == "MOTIF_REQUIS"

    r = client.post(
        url,
        json={"decision": "REFUSER", "motif": "Versement introuvable sur le relevé."},
        headers=headers(compta),
    )
    assert r.status_code == 200
    assert r.json()["statut"] == "REFUSE"
    assert r.json()["motif"] == "Versement introuvable sur le relevé."

    r = client.post(url, json={"decision": "VALIDER"}, headers=headers(compta))
    assert r.status_code == 409
    assert r.json()["code"] == "QUITUS_DEJA_DECIDE"

    # Après un refus, l'étudiant peut déposer un nouveau justificatif
    assert _soumettre(client, etudiant, reference="VIR-CORRIGE").status_code == 201


def test_cloisonnement_et_droits(client, db):
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    etudiant = creer_etudiant(db, "etu1", quitus_valide=False)
    autre = creer_etudiant(db, "etu2", matricule="2026-0998", quitus_valide=False)
    quitus_id = _soumettre(client, etudiant).json()["id"]
    _soumettre(client, autre, reference="VIR-2")

    # L'étudiant ne voit que ses propres quitus
    r = client.get("/api/v1/quitus-semestriels", headers=headers(etudiant))
    assert r.json()["total"] == 1
    assert client.get(
        "/api/v1/quitus-semestriels", headers=headers(compta)
    ).json()["total"] == 2

    # Seul le comptable décide ; le comptable ne dépose pas
    r = client.post(
        f"/api/v1/quitus-semestriels/{quitus_id}/validation",
        json={"decision": "VALIDER"},
        headers=headers(etudiant),
    )
    assert r.status_code == 403
    assert _soumettre(client, compta).status_code == 403

    r = client.post(
        "/api/v1/quitus-semestriels/00000000-0000-0000-0000-000000000000/validation",
        json={"decision": "VALIDER"},
        headers=headers(compta),
    )
    assert r.status_code == 404


def test_semestre_hors_annee_refuse(client, db):
    campus = creer_campus(db)
    etudiant = creer_etudiant(db, "etu1")
    r = client.post(
        "/api/v1/demandes",
        json={
            "annee_universitaire": ANNEE,
            "campus_id": str(campus.id),
            "type_chambre_souhaite": "SIMPLE",
            "avec_caution": True,
            "semestre": "2030-2031-S1",
        },
        headers=headers(etudiant),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "SEMESTRE_INCOHERENT"
