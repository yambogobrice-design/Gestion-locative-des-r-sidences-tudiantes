"""Tests des attributions transactionnelles (US03)."""

from app.models import EcheanceLoyer
from app.models.enums import Role, StatutDemande
from tests.utils import (
    creer_batiment,
    creer_campus,
    creer_chambre,
    creer_demande,
    creer_etudiant,
    creer_utilisateur,
    headers,
)


def _attribuer(client, gestion, demande_id, chambre_id):
    return client.post(
        "/api/v1/attributions",
        json={"demande_id": str(demande_id), "chambre_id": str(chambre_id)},
        headers=headers(gestion),
    )


def test_demande_non_validee_409(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus)  # EN_ATTENTE
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = _attribuer(client, gestion, demande.id, chambre.id)
    assert r.status_code == 409
    assert r.json()["code"] == "DEMANDE_NON_VALIDEE"


def test_attribution_reussie_201(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.VALIDEE)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = _attribuer(client, gestion, demande.id, chambre.id)
    assert r.status_code == 201
    corps = r.json()
    assert corps["statut_demande"] == "ATTRIBUEE"
    assert corps["places_disponibles"] == 0


def test_echeances_semestrielles_creees(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.VALIDEE)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    _attribuer(client, gestion, demande.id, chambre.id)
    echeances = db.query(EcheanceLoyer).all()
    assert len(echeances) == 2
    periodes = sorted(e.periode_concernee for e in echeances)
    assert periodes == ["2026-2027-S1", "2026-2027-S2"]


def test_attribution_existante_409(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.VALIDEE)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    assert _attribuer(client, gestion, demande.id, chambre.id).status_code == 201
    r = _attribuer(client, gestion, demande.id, chambre.id)
    assert r.status_code == 409
    assert r.json()["code"] == "ATTRIBUTION_EXISTANTE"


def test_chambre_complete_409(client, db):
    """Deux demandes validées pour une chambre simple : la 2e est refusée."""
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    chambre = creer_chambre(db, batiment)  # capacité 1
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    etudiant1 = creer_etudiant(db, "etu1", matricule="2026-0101")
    etudiant2 = creer_etudiant(db, "etu2", matricule="2026-0102")
    demande1 = creer_demande(db, etudiant1, campus, statut=StatutDemande.VALIDEE,
                             reference="DEM-2026-000001")
    demande2 = creer_demande(db, etudiant2, campus, statut=StatutDemande.VALIDEE,
                             reference="DEM-2026-000002")
    assert _attribuer(client, gestion, demande1.id, chambre.id).status_code == 201
    r = _attribuer(client, gestion, demande2.id, chambre.id)
    assert r.status_code == 409
    assert r.json()["code"] == "CHAMBRE_COMPLETE"


def test_campus_incompatible_409(client, db):
    campus = creer_campus(db)
    autre_campus = creer_campus(db, nom="Bobo-Dioulasso")
    batiment = creer_batiment(db, autre_campus, code="B1")
    chambre = creer_chambre(db, batiment)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.VALIDEE)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    r = _attribuer(client, gestion, demande.id, chambre.id)
    assert r.status_code == 409
    assert r.json()["code"] == "CHAMBRE_INCOMPATIBLE"


def test_liste_attributions_concierge_par_campus(client, db):
    from tests.utils import parcours_attribution

    ctx = parcours_attribution(db)
    r = client.get(
        "/api/v1/attributions",
        params={"campus_id": str(ctx["campus"].id), "actives": "true"},
        headers=headers(ctx["concierge"]),
    )
    assert r.status_code == 200
    corps = r.json()
    assert corps["total"] == 1
    assert corps["items"][0]["matricule"].startswith("2026-")
