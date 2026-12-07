"""Tests des états des lieux et du quitus (US09, US06)."""


from app.models import Chambre
from app.models.enums import Role, StatutDemande, TypeChambre
from tests.utils import (
    creer_attribution,
    creer_chambre,
    creer_demande,
    creer_etudiant,
    creer_utilisateur,
    headers,
    parcours_attribution,
)


def _etat(client, concierge, attribution_id, type_etat="ENTREE", retenue="0.00"):
    return client.post(
        f"/api/v1/attributions/{attribution_id}/etats-des-lieux",
        json={
            "type": type_etat,
            "date_constat": "2026-12-05T10:00:00",
            "observations": "Constat de test",
            "retenue_caution": retenue,
        },
        headers=headers(concierge),
    )


def _payer_loyer(client, compta, ctx, montant="180000.00"):
    return client.post(
        "/api/v1/paiements",
        json={
            "etudiant_id": str(ctx["etudiant"].id),
            "attribution_id": str(ctx["attribution"].id),
            "type": "LOYER",
            "montant": montant,
            "periode_concernee": "2026-2027-S1",
            "date_versement": "2026-12-01",
            "reference_paiement": "VIR-TEST-QUIT",
        },
        headers=headers(compta),
    )


def _quitus(client, gestion, attribution_id):
    return client.post(
        "/api/v1/quitus",
        json={"attribution_id": str(attribution_id)},
        headers=headers(gestion),
    )


def test_etat_entree_201(client, db):
    ctx = parcours_attribution(db)
    r = _etat(client, ctx["concierge"], ctx["attribution"].id)
    assert r.status_code == 201
    assert r.json()["type"] == "ENTREE"


def test_etat_doublon_409(client, db):
    ctx = parcours_attribution(db)
    assert _etat(client, ctx["concierge"], ctx["attribution"].id).status_code == 201
    r = _etat(client, ctx["concierge"], ctx["attribution"].id)
    assert r.status_code == 409
    assert r.json()["code"] == "ETAT_DES_LIEUX_EXISTANT"


def test_retenue_sur_entree_422(client, db):
    ctx = parcours_attribution(db)
    r = _etat(client, ctx["concierge"], ctx["attribution"].id, retenue="1000.00")
    assert r.status_code == 422
    assert r.json()["code"] == "RETENUE_INVALIDE"


def test_retenue_depasse_caution_422(client, db):
    ctx = parcours_attribution(db)
    r = _etat(client, ctx["concierge"], ctx["attribution"].id,
              type_etat="SORTIE", retenue="50000.00")
    assert r.status_code == 422
    assert r.json()["code"] == "RETENUE_DEPASSE_CAUTION"


def test_quitus_sans_sortie_409(client, db):
    ctx = parcours_attribution(db)
    r = _quitus(client, ctx["gestion"], ctx["attribution"].id)
    assert r.status_code == 409
    assert r.json()["code"] == "ETAT_SORTIE_MANQUANT"


def test_quitus_impaye_409(client, db):
    ctx = parcours_attribution(db, echeance_echue=True)
    _etat(client, ctx["concierge"], ctx["attribution"].id, type_etat="SORTIE")
    r = _quitus(client, ctx["gestion"], ctx["attribution"].id)
    assert r.status_code == 409
    assert r.json()["code"] == "IMPAYE"


def test_quitus_complet_201(client, db):
    """Parcours nominal : loyer payé, sortie avec retenue, quitus, place libérée."""
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    assert _payer_loyer(client, compta, ctx).status_code == 201
    client.post(
        "/api/v1/paiements",
        json={
            "etudiant_id": str(ctx["etudiant"].id),
            "attribution_id": str(ctx["attribution"].id),
            "type": "CAUTION",
            "montant": "60000.00",
            "periode_concernee": "2026-2027-S1",
            "date_versement": "2026-12-01",
            "reference_paiement": "VIR-TEST-CAUT",
        },
        headers=headers(compta),
    )
    _etat(client, ctx["concierge"], ctx["attribution"].id,
          type_etat="SORTIE", retenue="20000.00")
    r = _quitus(client, ctx["gestion"], ctx["attribution"].id)
    assert r.status_code == 201
    corps = r.json()
    assert corps["numero_quitus"].startswith("QUIT-")
    assert corps["montant_retenu"] == "20000.00"
    assert corps["montant_restitue"] == "40000.00"

    db.expire_all()
    chambre = db.get(Chambre, ctx["chambre"].id)
    assert chambre.places_disponibles == 1
    assert chambre.statut.value == "LIBRE"
    demande = ctx["demande"]
    db.refresh(demande)
    assert demande.statut == StatutDemande.CLOTUREE


def test_quitus_pdf_200(client, db):
    ctx = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    _payer_loyer(client, compta, ctx)
    _etat(client, ctx["concierge"], ctx["attribution"].id, type_etat="SORTIE")
    quitus_id = _quitus(client, ctx["gestion"], ctx["attribution"].id).json()["id"]
    r = client.get(
        f"/api/v1/quitus/{quitus_id}/pdf", headers=headers(ctx["gestion"])
    )
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"


def test_concierge_autre_campus_403(client, db):
    ctx = parcours_attribution(db)
    autre = creer_utilisateur(db, "concierge2", Role.CONCIERGE)
    r = _etat(client, autre, ctx["attribution"].id)
    assert r.status_code == 403


# --- QA-04 : la place est libérée au retour des clés (constat de sortie) ------------


def test_sortie_libere_la_place_au_retour_des_cles(client, db):
    """Non-régression QA-04 : la place revient dès le constat de sortie, sans attendre
    le quitus ; le dossier financier (attribution, demande) reste ouvert."""
    ctx = parcours_attribution(db)
    r = _etat(client, ctx["concierge"], ctx["attribution"].id, type_etat="SORTIE")
    assert r.status_code == 201

    db.expire_all()
    chambre = db.get(Chambre, ctx["chambre"].id)
    assert chambre.places_disponibles == chambre.capacite == 1
    assert chambre.statut.value == "LIBRE"
    db.refresh(ctx["attribution"])
    db.refresh(ctx["demande"])
    assert ctx["attribution"].active is True
    assert ctx["demande"].statut != StatutDemande.CLOTUREE


def test_quitus_ne_libere_pas_une_seconde_fois(client, db):
    """Non-régression QA-04 : chambre double occupée par deux étudiants ; la sortie et
    le quitus du premier rendent une seule place, l'autre reste occupée."""
    ctx = parcours_attribution(db, suffixe="d")
    double = creer_chambre(db, ctx["batiment"], numero="201", type_chambre=TypeChambre.DOUBLE)
    attributions = []
    for k in (1, 2):
        etudiant = creer_etudiant(db, f"etudiantd{k}", matricule=f"2026-2d{k}")
        demande = creer_demande(db, etudiant, ctx["campus"], statut=StatutDemande.VALIDEE,
                                reference=f"DEM-2026-1d{k}", type_chambre=TypeChambre.DOUBLE)
        attributions.append(creer_attribution(db, demande, double))
    attribution_a = attributions[0]
    db.expire_all()
    assert db.get(Chambre, double.id).places_disponibles == 0

    assert _etat(client, ctx["concierge"], attribution_a.id, type_etat="SORTIE").status_code == 201
    assert _quitus(client, ctx["gestion"], attribution_a.id).status_code == 201

    db.expire_all()
    chambre = db.get(Chambre, double.id)
    assert chambre.places_disponibles == 1
    assert chambre.statut.value == "ATTRIBUEE"
