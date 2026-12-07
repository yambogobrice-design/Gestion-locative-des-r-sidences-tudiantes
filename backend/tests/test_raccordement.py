"""Données lues par les écrans : instruction des demandes, maintenance, bâtiments,
liste des étudiants, suivi des paiements et profil courant."""

from app.models.enums import GenreBatiment, Role, StatutDemande, TypeChambre
from tests.utils import (
    ANNEE,
    creer_batiment,
    creer_campus,
    creer_chambre,
    creer_demande,
    creer_etudiant,
    creer_utilisateur,
    headers,
    parcours_attribution,
)


def _statut(client, gestion, demande_id, statut, motif=None):
    corps = {"statut": statut}
    if motif:
        corps["motif"] = motif
    return client.patch(
        f"/api/v1/demandes/{demande_id}/statut", json=corps, headers=headers(gestion)
    )


def test_instruction_liste_attente_puis_validation(client, db):
    campus = creer_campus(db)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus)

    r = _statut(client, gestion, demande.id, "EN_INSTRUCTION")
    assert r.status_code == 200
    assert r.json()["statut"] == "EN_INSTRUCTION"
    assert r.json()["date_decision"] is not None

    r = _statut(client, gestion, demande.id, "LISTE_ATTENTE")
    assert r.status_code == 422
    assert r.json()["code"] == "MOTIF_REQUIS"

    r = _statut(client, gestion, demande.id, "LISTE_ATTENTE", "Plus de chambre simple.")
    assert r.status_code == 200
    assert r.json()["motif"] == "Plus de chambre simple."

    # L'étudiant voit le statut et le motif dans son suivi
    mine = client.get("/api/v1/demandes/miennes", headers=headers(etudiant)).json()
    assert mine["items"][0]["statut"] == "LISTE_ATTENTE"
    assert mine["items"][0]["motif"] == "Plus de chambre simple."

    assert _statut(client, gestion, demande.id, "VALIDEE").status_code == 200
    r = _statut(client, gestion, demande.id, "EN_INSTRUCTION")
    assert r.status_code == 409
    assert r.json()["code"] == "TRANSITION_INVALIDE"


def test_maintenance_d_une_chambre(client, db):
    campus = creer_campus(db)
    batiment = creer_batiment(db, campus)
    libre = creer_chambre(db, batiment, "101")
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    etudiant = creer_etudiant(db, "etu1")
    demande = creer_demande(db, etudiant, campus, statut=StatutDemande.VALIDEE)

    r = client.patch(
        f"/api/v1/chambres/{libre.id}/maintenance",
        json={"en_maintenance": True},
        headers=headers(gestion),
    )
    assert r.status_code == 200
    assert r.json()["en_maintenance"] is True
    assert r.json()["batiment_code"] == "B2"

    # Une chambre en maintenance n'est ni disponible ni attribuable
    dispo = client.get(
        "/api/v1/chambres?disponible=true", headers=headers(gestion)
    ).json()
    assert dispo["total"] == 0
    r = client.post(
        "/api/v1/attributions",
        json={"demande_id": str(demande.id), "chambre_id": str(libre.id)},
        headers=headers(gestion),
    )
    assert r.status_code == 409
    assert r.json()["code"] == "CHAMBRE_EN_MAINTENANCE"

    r = client.patch(
        f"/api/v1/chambres/{libre.id}/maintenance",
        json={"en_maintenance": False},
        headers=headers(gestion),
    )
    assert r.json()["en_maintenance"] is False


def test_chambre_occupee_ne_passe_pas_en_maintenance(client, db):
    p = parcours_attribution(db)
    r = client.patch(
        f"/api/v1/chambres/{p['chambre'].id}/maintenance",
        json={"en_maintenance": True},
        headers=headers(p["gestion"]),
    )
    assert r.status_code == 409
    assert r.json()["code"] == "CHAMBRE_OCCUPEE"
    r = client.patch(
        "/api/v1/chambres/00000000-0000-0000-0000-000000000000/maintenance",
        json={"en_maintenance": True},
        headers=headers(p["gestion"]),
    )
    assert r.status_code == 404


def test_batiment_selon_le_sexe(client, db):
    campus = creer_campus(db)
    garcons = creer_batiment(db, campus, "B2")
    filles = creer_batiment(db, campus, "B10")
    filles.genre_habituel = GenreBatiment.FEMININ
    db.commit()
    chambre_garcons = creer_chambre(db, garcons, "101")
    chambre_filles = creer_chambre(db, filles, "101")
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    etudiante = creer_etudiant(db, "etu1", sexe="F")
    demande = creer_demande(db, etudiante, campus, statut=StatutDemande.VALIDEE)

    r = client.post(
        "/api/v1/attributions",
        json={"demande_id": str(demande.id), "chambre_id": str(chambre_garcons.id)},
        headers=headers(gestion),
    )
    assert r.status_code == 409
    assert r.json()["code"] == "BATIMENT_INCOMPATIBLE"

    r = client.post(
        "/api/v1/attributions",
        json={"demande_id": str(demande.id), "chambre_id": str(chambre_filles.id)},
        headers=headers(gestion),
    )
    assert r.status_code == 201

    # La demande porte désormais la chambre attribuée ; la chambre, son occupante
    mine = client.get("/api/v1/demandes/miennes", headers=headers(etudiante)).json()
    assert mine["items"][0]["chambre_libelle"] == "B10-101"
    assert mine["items"][0]["cles_remises"] is False
    chambres = client.get("/api/v1/chambres", headers=headers(gestion)).json()["items"]
    occupee = next(c for c in chambres if c["id"] == str(chambre_filles.id))
    assert occupee["occupants"] == [str(etudiante.id)]


def test_liste_des_etudiants(client, db):
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    etudiant = creer_etudiant(db, "etu1", nom="KABORE", sexe="F")
    creer_etudiant(db, "etu2", matricule="2026-0998", quitus_valide=False)

    r = client.get("/api/v1/etudiants", headers=headers(gestion))
    assert r.status_code == 200
    items = {e["matricule"]: e for e in r.json()["items"]}
    assert items["2026-0999"]["quitus_statut"] == "VALIDE"
    assert items["2026-0999"]["sexe"] == "F"
    assert items["2026-0998"]["quitus_statut"] is None

    assert client.get("/api/v1/etudiants", headers=headers(etudiant)).status_code == 403


def test_suivi_des_paiements(client, db):
    p = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    autre = creer_etudiant(db, "etu-autre", matricule="2026-0998")

    lignes = client.get("/api/v1/paiements/suivi", headers=headers(compta)).json()
    natures = sorted(ligne["nature"] for ligne in lignes)
    assert natures == ["CAUTION", "LOYER"]
    loyer = next(ligne for ligne in lignes if ligne["nature"] == "LOYER")
    assert loyer["statut"] == "EN_ATTENTE"
    assert loyer["chambre"] == "B2-101"
    assert loyer["date_echeance"] is not None

    r = client.post(
        "/api/v1/paiements",
        json={
            "etudiant_id": str(p["etudiant"].id),
            "type": "LOYER",
            "montant": loyer["montant_du"],
            "periode_concernee": f"{ANNEE}-S1",
            "date_versement": "2026-10-05",
            "reference_paiement": "VIR-SUIVI-1",
        },
        headers=headers(compta),
    )
    assert r.status_code == 201
    lignes = client.get(
        "/api/v1/paiements/suivi", headers=headers(p["etudiant"])
    ).json()
    loyer = next(ligne for ligne in lignes if ligne["nature"] == "LOYER")
    assert loyer["statut"] == "REGLE"
    assert loyer["numero_recu"].startswith("RECU-2026-")

    assert client.get("/api/v1/paiements/suivi", headers=headers(autre)).json() == []


def test_profil_et_remise_des_cles(client, db):
    p = parcours_attribution(db)
    moi = client.get("/api/v1/auth/moi", headers=headers(p["etudiant"])).json()
    assert moi["identifiant"] == "etudianta"
    assert moi["autorisation_acces_valide"] is True

    # Le concierge lit les chambres de son campus et remet les clés
    assert client.get(
        "/api/v1/chambres", headers=headers(p["concierge"])
    ).status_code == 200
    r = client.post(
        f"/api/v1/attributions/{p['attribution'].id}/etats-des-lieux",
        json={"type": "ENTREE", "date_constat": "2026-10-01T09:00:00"},
        headers=headers(p["concierge"]),
    )
    assert r.status_code == 201
    mine = client.get("/api/v1/demandes/miennes", headers=headers(p["etudiant"])).json()
    assert mine["items"][0]["cles_remises"] is True


def test_derogations_et_occupation_exceptionnelle(client, db):
    campus = creer_campus(db)
    garcons = creer_batiment(db, campus, "B2")
    double = creer_chambre(db, garcons, "103", type_chambre=TypeChambre.DOUBLE)
    gestion = creer_utilisateur(db, "gestion", Role.GESTIONNAIRE_DSG)
    concierge = creer_utilisateur(db, "concierge", Role.CONCIERGE, campus=campus)
    etudiante = creer_etudiant(db, "etu1", sexe="F")
    demande = creer_demande(db, etudiante, campus, statut=StatutDemande.VALIDEE)
    corps = {"demande_id": str(demande.id), "chambre_id": str(double.id)}

    r = client.post("/api/v1/attributions", json=corps, headers=headers(gestion))
    assert r.json()["code"] == "CHAMBRE_INCOMPATIBLE"
    r = client.post(
        "/api/v1/attributions",
        json={**corps, "derogation_type": True, "date_sortie_prevue": "2027-01-31"},
        headers=headers(gestion),
    )
    assert r.status_code == 422
    assert r.json()["code"] == "AUTORISATION_REQUISE"
    r = client.post(
        "/api/v1/attributions",
        json={
            **corps,
            "derogation_type": True,
            "derogation_mixite": True,
            "date_sortie_prevue": "2027-01-31",
            "autorise_par": "Directeur des services généraux",
        },
        headers=headers(gestion),
    )
    assert r.status_code == 201

    liste = client.get("/api/v1/attributions", headers=headers(concierge)).json()
    assert liste["items"][0]["reference_suivi"] == demande.reference_suivi
    assert liste["items"][0]["date_sortie_prevue"] == "2027-01-31"


def test_liste_des_attestations_delivrees(client, db):
    p = parcours_attribution(db)
    compta = creer_utilisateur(db, "compta", Role.COMPTABLE)
    assert client.get("/api/v1/attestations", headers=headers(compta)).json() == []

    r = client.post(
        "/api/v1/attestations",
        json={"etudiant_id": str(p["etudiant"].id), "annee_concernee": ANNEE},
        headers=headers(compta),
    )
    assert r.status_code == 201
    liste = client.get("/api/v1/attestations", headers=headers(compta)).json()
    assert [a["numero_attestation"] for a in liste] == [r.json()["numero_attestation"]]
    liste = client.get(
        f"/api/v1/attestations?etudiant_id={p['etudiant'].id}", headers=headers(compta)
    ).json()
    assert len(liste) == 1
    assert client.get(
        "/api/v1/attestations", headers=headers(p["etudiant"])
    ).status_code == 403
