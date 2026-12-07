"""Tests des paiements et des reçus (US04)."""

from app.models.enums import Role
from tests.utils import creer_utilisateur, headers, parcours_attribution


def _payer(client, compta, etudiant_id, attribution_id, type_paiement="LOYER",
           montant="180000.00", periode="2026-2027-S1", reference="VIR-TEST-001"):
    return client.post(
        "/api/v1/paiements",
        json={
            "etudiant_id": str(etudiant_id),
            "attribution_id": str(attribution_id) if attribution_id else None,
            "type": type_paiement,
            "montant": montant,
            "periode_concernee": periode,
            "date_versement": "2026-12-01",
            "reference_paiement": reference,
        },
        headers=headers(compta),
    )


def test_paiement_loyer_201(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id)
    assert r.status_code == 201
    corps = r.json()
    assert corps["numero_recu"].startswith("RECU-2026-")
    assert corps["solde"] == "0.00"


def test_reference_dupliquee_409(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    assert _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id).status_code == 201
    r = _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id)
    assert r.status_code == 409
    assert r.json()["code"] == "REFERENCE_PAIEMENT_DEJA_UTILISEE"


def test_montant_depasse_422(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id,
               montant="999999.00")
    assert r.status_code == 422
    assert r.json()["code"] == "MONTANT_DEPASSE"


def test_payeur_incoherent_422(client, db):
    ctx = parcours_attribution(db, suffixe="a")
    ctx2 = parcours_attribution(db, suffixe="b")
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = _payer(client, compta, ctx2["etudiant"].id, ctx["attribution"].id)
    assert r.status_code == 422
    assert r.json()["code"] == "ATTRIBUTION_INCOHERENTE"


def test_caution_201(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id,
               type_paiement="CAUTION", montant="60000.00",
               reference="VIR-TEST-CAUT")
    assert r.status_code == 201
    assert r.json()["solde"] == "0.00"


def test_periode_invalide_422(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = _payer(client, compta, ctx["etudiant"].id, ctx["attribution"].id,
               periode="2026-2027-S3")
    assert r.status_code == 422
    assert r.json()["code"] == "VALIDATION"


def test_recu_pdf_200(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    paiement_id = _payer(
        client, compta, ctx["etudiant"].id, ctx["attribution"].id
    ).json()["id"]
    r = client.get(f"/api/v1/paiements/{paiement_id}/recu", headers=headers(compta))
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"


def test_recu_introuvable_404(client, db):
    from uuid import uuid4

    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    r = client.get(f"/api/v1/paiements/{uuid4()}/recu", headers=headers(compta))
    assert r.status_code == 404
    assert r.json()["code"] == "PAIEMENT_INTROUVABLE"
