"""Scénarios US13 de bout en bout : photos fictives -> vision -> proposition de retenue.

Les photos sont générées (aucune photo réelle) : la position des dégradations est connue.
"""
import json

import cv2
import numpy as np
import pytest

from passeport_chambre import (ErreurMetier, ParametresVision, analyser_etat_des_lieux, appliquer_corrections,
                               charger_bareme, valider_retenue)
from passeport_chambre import synthetique as s

BAREME = charger_bareme()


def _iou(a, b):
    return s.iou(a, b)


def _factures(r):
    return [c for c in r["constats"] if c["pris_en_compte"]]


# ---------------------------------------------------------------------------
# 1. Défaut déjà présent
# ---------------------------------------------------------------------------

def test_defaut_deja_present_sur_les_deux_photos_non_facture():
    zone = s.generer_zone(101, nouvelles=[], preexistantes=[("tache", (0.5, 0.45), 1.2)])
    r = analyser_etat_des_lieux([{"zone": "bureau", **zone["paires"][0]}])
    assert r["statut"] == "PROPOSITION"
    assert _factures(r) == []
    assert r["retenue_proposee_fcfa"] == "0.00"
    assert r["restitution_proposee_fcfa"] == "50000.00"


def test_defaut_consigne_a_l_entree_classe_preexistant():
    """Défaut noté sur la fiche d'entrée (US09) mais peu visible sur la photo d'entrée."""
    zone = s.generer_zone(102, nouvelles=[("trou_casse", (0.45, 0.5), 1.0)])
    b = zone["verite"][0][0]["bbox_entree"]
    declare = {"description": "trou noté à l'entrée",
               "bbox": {"x": b["x"] - 0.01, "y": b["y"] - 0.01, "largeur": b["largeur"] + 0.02,
                        "hauteur": b["hauteur"] + 0.02}}
    r = analyser_etat_des_lieux([{"zone": "armoire", **zone["paires"][0], "defauts_preexistants": [declare]}])
    assert [c["statut"] for c in r["constats"]] == ["PREEXISTANT"]
    assert r["retenue_proposee_fcfa"] == "0.00"
    assert r["statut"] == "PROPOSITION"


def test_defaut_consigne_mais_nettement_agrandi_a_verifier():
    zone = s.generer_zone(103, nouvelles=[("tache", (0.45, 0.5), 1.6)])
    b = zone["verite"][0][0]["bbox_entree"]
    petit = {"description": "petite tache notée à l'entrée",
             "bbox": {"x": b["x"] + b["largeur"] / 3, "y": b["y"] + b["hauteur"] / 3,
                      "largeur": b["largeur"] / 3, "hauteur": b["hauteur"] / 3}}
    r = analyser_etat_des_lieux([{"zone": "mur", **zone["paires"][0], "defauts_preexistants": [petit]}])
    assert [c["statut"] for c in r["constats"]] == ["A_VERIFIER"]
    assert "aggravation" in r["constats"][0]["motif"]
    assert r["statut"] == "A_VERIFIER"
    assert r["retenue_proposee_fcfa"] == "0.00"


# ---------------------------------------------------------------------------
# 2. Nouvelle dégradation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("type_degradation", ["trou_casse", "tache", "rayure_fissure"])
def test_nouvelle_degradation_localisee_et_facturee(type_degradation):
    zone = s.generer_zone(110, nouvelles=[(type_degradation, (0.55, 0.45), 1.0)])
    verite = zone["verite"][0][0]
    r = analyser_etat_des_lieux([{"zone": "mur_lit", **zone["paires"][0]}])
    assert r["statut"] == "PROPOSITION"
    assert len(r["constats"]) == 1
    c = r["constats"][0]
    assert c["statut"] == "NOUVELLE" and c["pris_en_compte"]
    assert c["type"] == type_degradation
    assert _iou(c["bbox_entree"], verite["bbox_entree"]) >= 0.3
    assert _iou(c["bbox_sortie"], verite["bbox_sortie"]) >= 0.3
    montant = BAREME.montant(c["type"], c["gravite"])
    assert c["montant_fcfa"] == f"{montant:.2f}"
    assert r["retenue_proposee_fcfa"] == f"{montant:.2f}"
    assert r["restitution_proposee_fcfa"] == f"{50000 - montant:.2f}"


def test_photos_sur_disque_et_annotations(tmp_path):
    zone = s.generer_zone(111, nouvelles=[("trou_casse", (0.5, 0.5), 1.0)])
    for nom in ("entree", "sortie"):
        cv2.imencode(".jpg", zone["paires"][0][nom])[1].tofile(str(tmp_path / f"{nom}.jpg"))
    r = analyser_etat_des_lieux([{"zone": "mur", "entree": tmp_path / "entree.jpg", "sortie": tmp_path / "sortie.jpg"}],
                                dossier_annotations=tmp_path / "annot")
    assert [c["statut"] for c in r["constats"]] == ["NOUVELLE"]
    assert (tmp_path / "annot" / "paire00_mur_annotee.jpg").is_file()


# ---------------------------------------------------------------------------
# 3. Photos manquantes ou difficilement comparables -> A_VERIFIER
# ---------------------------------------------------------------------------

def _cas_difficiles():
    base = s.generer_zone(120, nouvelles=[("tache", (0.5, 0.45), 1.0)])["paires"][0]
    autre_scene = s.generer_zone(999)["paires"][0]["sortie"]
    floue = cv2.GaussianBlur(base["sortie"], (0, 0), 6)
    sombre = (base["sortie"].astype(np.float32) * 0.12).astype(np.uint8)
    return [
        ("sortie_absente", base["entree"], None, "PHOTO_MANQUANTE"),
        ("entree_absente", None, base["sortie"], "PHOTO_MANQUANTE"),
        ("fichier_inexistant", base["entree"], "inexistant/sortie.jpg", "PHOTO_MANQUANTE"),
        ("octets_illisibles", base["entree"], b"pas une image", "PHOTO_ILLISIBLE"),
        ("autre_piece", base["entree"], autre_scene, "CLICHES_NON_COMPARABLES"),
        ("photo_floue", base["entree"], floue, "PHOTO_FLOUE"),
        ("photo_sombre", base["entree"], sombre, "EXPOSITION_INADAPTEE"),
    ]


@pytest.mark.parametrize("nom,entree,sortie,raison", _cas_difficiles(), ids=lambda v: v if isinstance(v, str) else "")
def test_photos_difficiles_renvoient_a_verifier(nom, entree, sortie, raison):
    r = analyser_etat_des_lieux([{"zone": "mur", "entree": entree, "sortie": sortie}])
    assert r["statut"] == "A_VERIFIER"
    assert r["zones"][0]["statut"] == "A_VERIFIER"
    assert raison in r["zones"][0]["raisons"]
    assert r["zones_a_verifier"][0]["niveau"] == "ZONE"
    assert r["constats"] == []
    assert r["retenue_proposee_fcfa"] == "0.00"
    with pytest.raises(ErreurMetier) as exc:
        valider_retenue(r)
    assert exc.value.code == "CONSTATS_A_VERIFIER"


def test_zone_a_verifier_n_empeche_pas_les_autres_zones():
    ok = s.generer_zone(121, nouvelles=[("trou_casse", (0.5, 0.5), 1.0)])["paires"][0]
    r = analyser_etat_des_lieux([{"zone": "mur", **ok}, {"zone": "fenetre", "entree": ok["entree"], "sortie": None}])
    assert r["statut"] == "A_VERIFIER"
    assert len(_factures(r)) == 1  # le montant reste proposé pour la zone analysée
    corrige = appliquer_corrections(r, [{"action": "VALIDER_ZONE", "zone": "fenetre", "paire": 1,
                                         "commentaire": "contrôlée sur place"}])
    assert corrige["statut"] == "PROPOSITION"
    assert valider_retenue(corrige)["statut"] == "VALIDEE"


def test_resultat_incertain_non_facture_puis_confirme_par_le_concierge():
    paire = s.generer_zone(122, nouvelles=[("tache", (0.5, 0.45), 1.0)])["paires"][0]
    exigeant = ParametresVision(confiance_min=1.01)  # force l'incertitude
    r = analyser_etat_des_lieux([{"zone": "mur", **paire}], parametres=exigeant)
    assert r["statut"] == "A_VERIFIER"
    assert [c["statut"] for c in r["constats"]] == ["A_VERIFIER"]
    assert r["retenue_proposee_fcfa"] == "0.00"
    corrige = appliquer_corrections(r, [{"action": "CONFIRMER", "constat_id": r["constats"][0]["id"]}])
    assert corrige["statut"] == "PROPOSITION"
    assert corrige["retenue_proposee_fcfa"] == corrige["constats"][0]["montant_fcfa"] != "0.00"


# ---------------------------------------------------------------------------
# 4. Même dégradation visible sur deux photos -> comptée une fois
# ---------------------------------------------------------------------------

def test_meme_degradation_sur_deux_photos_comptee_une_fois():
    zone = s.generer_zone(130, nouvelles=[("rayure_fissure", (0.5, 0.45), 1.2)], n_paires=2)
    r = analyser_etat_des_lieux([{"zone": "porte", **p} for p in zone["paires"]])
    assert len(r["constats"]) == 2
    premier, second = r["constats"]
    assert premier["statut"] == "NOUVELLE" and premier["pris_en_compte"]
    assert second["statut"] == "DOUBLON" and not second["pris_en_compte"]
    assert second["doublon_de"] == premier["id"]
    assert r["retenue_proposee_fcfa"] == premier["montant_fcfa"]


def test_degradations_distinctes_de_deux_angles_comptees_separement():
    zone = s.generer_zone(131, nouvelles=[("trou_casse", (0.4, 0.4), 1.0), ("tache", (0.62, 0.55), 1.0)], n_paires=2)
    r = analyser_etat_des_lieux([{"zone": "mur", **p} for p in zone["paires"]])
    assert sorted(c["statut"] for c in r["constats"]) == ["DOUBLON", "DOUBLON", "NOUVELLE", "NOUVELLE"]
    assert len(_factures(r)) == 2


# ---------------------------------------------------------------------------
# 5. Retenue supérieure à la caution -> plafonnée
# ---------------------------------------------------------------------------

def test_retenue_depassant_la_caution_plafonnee():
    positions = [(x, y) for y in (0.30, 0.62) for x in (0.30, 0.50, 0.70)]
    zone = s.generer_zone(140, nouvelles=[("trou_casse", pos, 2.0) for pos in positions])
    r = analyser_etat_des_lieux([{"zone": "chambre", **zone["paires"][0]}])
    assert len(_factures(r)) == 6
    assert float(r["retenue_brute_fcfa"]) > 50000
    assert r["plafonnement_applique"] is True
    assert r["retenue_proposee_fcfa"] == "50000.00"
    assert r["restitution_proposee_fcfa"] == "0.00"
    with pytest.raises(ErreurMetier) as exc:
        valider_retenue(r, retenue_finale_fcfa="60000", motif="test")
    assert exc.value.code == "RETENUE_SUPERIEURE_A_LA_CAUTION"


# ---------------------------------------------------------------------------
# JSON stable
# ---------------------------------------------------------------------------

CLES_RACINE = [
    "schema_version", "user_story", "version_modele", "statut", "validation_requise", "caution_versee_fcfa",
    "bareme", "constats", "zones", "zones_a_verifier", "retenue_brute_fcfa", "plafonnement_applique",
    "retenue_proposee_fcfa", "restitution_proposee_fcfa", "avertissements", "historique_corrections", "validation",
]
CLES_CONSTAT = [
    "id", "zone", "paire", "source", "statut", "type", "gravite", "confiance", "bbox_entree", "bbox_sortie",
    "surface_relative", "motif", "doublon_de", "corrige_par_concierge", "mesures", "montant_fcfa", "pris_en_compte",
]


def test_json_stable_et_deterministe():
    zone = s.generer_zone(150, nouvelles=[("trou_casse", (0.5, 0.5), 1.0)])
    paires = [{"zone": "mur", **zone["paires"][0]}]
    r1 = analyser_etat_des_lieux(paires)
    r2 = analyser_etat_des_lieux(paires)
    assert json.dumps(r1, ensure_ascii=False) == json.dumps(r2, ensure_ascii=False)
    assert list(r1) == CLES_RACINE
    assert list(r1["constats"][0]) == CLES_CONSTAT
    assert r1["bareme"]["fictif"] is True
    assert r1["validation_requise"] is True
