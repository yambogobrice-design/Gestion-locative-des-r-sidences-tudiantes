"""Calcul financier US13, indépendant de la vision."""
import json
from decimal import Decimal

import pytest

from passeport_chambre import ErreurMetier, appliquer_corrections, calculer_proposition, charger_bareme, valider_retenue
from passeport_chambre.bareme import bareme_depuis_dict

BAREME = charger_bareme()


def constat(cid, type_="trou_casse", gravite="MOYENNE", statut="NOUVELLE", zone="mur"):
    return {"id": cid, "zone": zone, "paire": 0, "source": "VISION", "statut": statut, "type": type_,
            "gravite": gravite, "confiance": 0.9, "bbox_entree": None, "bbox_sortie": None,
            "surface_relative": None, "motif": "", "doublon_de": None, "corrige_par_concierge": False,
            "mesures": None}


def zone(nom="mur", paire=0, statut="ANALYSEE"):
    return {"zone": nom, "paire": paire, "statut": statut, "raisons": [] if statut == "ANALYSEE" else ["PHOTO_MANQUANTE"],
            "details": [], "verifiee_par_concierge": False, "qualite": {}, "defauts_preexistants": []}


def proposition(constats, zones=None, caution="50000.00"):
    zones = zones if zones is not None else [zone()]
    r = {"constats": constats, "zones": zones, "caution_versee_fcfa": caution,
         "historique_corrections": [], "validation": None, "validation_requise": True}
    r.update(calculer_proposition(constats, zones, caution, BAREME))
    return r


def test_seules_les_nouvelles_degradations_sont_facturees():
    r = proposition([constat("a"), constat("b", statut="PREEXISTANT"), constat("c", statut="DOUBLON"),
                     constat("d", statut="REJETE"), constat("e", statut="A_VERIFIER")])
    assert [c["pris_en_compte"] for c in r["constats"]] == [True, False, False, False, False]
    assert r["retenue_proposee_fcfa"] == "12500.00"
    assert r["restitution_proposee_fcfa"] == "37500.00"
    assert r["statut"] == "A_VERIFIER"  # le constat e reste à trancher


def test_une_degradation_n_est_comptee_qu_une_fois():
    r = proposition([constat("a"), constat("a")])
    assert r["retenue_brute_fcfa"] == "12500.00"


@pytest.mark.parametrize("caution,retenue,restitution", [
    ("50000.00", "50000.00", "0.00"),
    ("30000", "30000.00", "0.00"),
    ("100000", "75000.00", "25000.00"),
])
def test_plafonnement_a_la_caution_versee(caution, retenue, restitution):
    r = proposition([constat(str(i), gravite="IMPORTANTE") for i in range(3)], caution=caution)  # 3 x 25 000
    assert r["retenue_brute_fcfa"] == "75000.00"
    assert r["retenue_proposee_fcfa"] == retenue
    assert r["restitution_proposee_fcfa"] == restitution
    assert r["plafonnement_applique"] is (Decimal(caution) < 75000)


def test_montants_jamais_en_flottant():
    with pytest.raises(ValueError):
        proposition([constat("a")], caution=50000.0)
    with pytest.raises(ValueError):
        proposition([constat("a")], caution="-1")


def test_bareme_incomplet_refuse():
    with pytest.raises(ValueError):
        bareme_depuis_dict({"tarifs": {"tache": {"LEGERE": "1000"}}})


# ---------------------------------------------------------------------------
# Corrections du concierge
# ---------------------------------------------------------------------------

def test_corrections_du_concierge_recalculent_la_proposition():
    r = proposition([constat("a"), constat("b", type_="tache", gravite="LEGERE"), constat("c", statut="A_VERIFIER")])
    corrige = appliquer_corrections(r, [
        {"action": "REJETER", "constat_id": "a", "commentaire": "ombre portée"},
        {"action": "MODIFIER", "constat_id": "b", "gravite": "IMPORTANTE"},
        {"action": "MODIFIER", "constat_id": "c", "type": "rayure_fissure", "gravite": "LEGERE"},
        {"action": "AJOUTER", "zone": "salle_de_bain", "type": "autre", "gravite": "MOYENNE",
         "commentaire": "robinet cassé"},
    ])
    statuts = {c["id"]: c["statut"] for c in corrige["constats"]}
    assert statuts == {"a": "REJETE", "b": "NOUVELLE", "c": "NOUVELLE", "salle_de_bain-M01": "NOUVELLE"}
    # 10 000 (tache importante) + 3 000 (rayure légère) + 5 000 (autre moyenne)
    assert corrige["retenue_proposee_fcfa"] == "18000.00"
    assert corrige["statut"] == "PROPOSITION"
    assert all(c["corrige_par_concierge"] for c in corrige["constats"])
    assert len(corrige["historique_corrections"]) == 4
    assert r["retenue_proposee_fcfa"] == "15000.00"  # l'original (12 500 + 2 500) n'est pas modifié


def test_concierge_peut_marquer_un_doublon():
    r = proposition([constat("a"), constat("b")])
    corrige = appliquer_corrections(r, [{"action": "MODIFIER", "constat_id": "b", "doublon_de": "a"}])
    assert corrige["constats"][1]["statut"] == "DOUBLON"
    assert corrige["retenue_proposee_fcfa"] == "12500.00"


@pytest.mark.parametrize("correction,code", [
    ({"action": "CONFIRMER", "constat_id": "zz"}, "CONSTAT_INTROUVABLE"),
    ({"action": "SUPPRIMER", "constat_id": "a"}, "ACTION_INVALIDE"),
    ({"action": "MODIFIER", "constat_id": "a", "type": "graffiti"}, "TYPE_INVALIDE"),
    ({"action": "MODIFIER", "constat_id": "a", "gravite": "ENORME"}, "GRAVITE_INVALIDE"),
    ({"action": "VALIDER_ZONE", "zone": "mur", "paire": 7}, "ZONE_INTROUVABLE"),
    ({"action": "AJOUTER", "zone": "mur"}, "CHAMPS_REQUIS"),
])
def test_corrections_invalides(correction, code):
    with pytest.raises(ErreurMetier) as exc:
        appliquer_corrections(proposition([constat("a")]), [correction])
    assert exc.value.code == code
    assert set(exc.value.to_dict()) == {"code", "message", "champs"}


# ---------------------------------------------------------------------------
# Validation du gestionnaire DSG
# ---------------------------------------------------------------------------

def test_validation_par_defaut_reprend_la_proposition():
    v = valider_retenue(proposition([constat("a")]))
    assert v["statut"] == "VALIDEE" and v["validation_requise"] is False
    assert v["validation"] == {"retenue_validee_fcfa": "12500.00", "restitution_validee_fcfa": "37500.00",
                               "ecart_avec_proposition_fcfa": "0.00", "motif": None}
    json.dumps(v)


def test_validation_avec_montant_ajuste_exige_un_motif():
    r = proposition([constat("a")])
    with pytest.raises(ErreurMetier) as exc:
        valider_retenue(r, retenue_finale_fcfa="10000")
    assert exc.value.code == "MOTIF_REQUIS"
    v = valider_retenue(r, retenue_finale_fcfa="10000", motif="réparation partielle par l'étudiant")
    assert v["validation"]["retenue_validee_fcfa"] == "10000.00"
    assert v["validation"]["restitution_validee_fcfa"] == "40000.00"


def test_validation_refusee_si_retenue_superieure_a_la_caution_ou_deja_validee():
    r = proposition([constat("a")])
    with pytest.raises(ErreurMetier) as exc:
        valider_retenue(r, retenue_finale_fcfa="50000.01", motif="x")
    assert exc.value.code == "RETENUE_SUPERIEURE_A_LA_CAUTION"
    v = valider_retenue(r)
    for appel in (lambda: valider_retenue(v), lambda: appliquer_corrections(v, [])):
        with pytest.raises(ErreurMetier) as exc:
            appel()
        assert exc.value.code == "DEJA_VALIDEE"


def test_validation_refusee_tant_qu_une_zone_est_a_verifier():
    r = proposition([constat("a")], zones=[zone(), zone("fenetre", 1, "A_VERIFIER")])
    assert r["statut"] == "A_VERIFIER"
    with pytest.raises(ErreurMetier) as exc:
        valider_retenue(r)
    assert exc.value.code == "CONSTATS_A_VERIFIER"
