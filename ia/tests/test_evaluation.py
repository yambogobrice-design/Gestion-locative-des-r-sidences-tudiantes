"""Évaluation de la vision sur le jeu synthétique (L4 B.4) : métriques et détail des erreurs."""
from passeport_chambre.evaluation import TYPES_TESTES, evaluer

NATURES = {"abstention", "fausse_alerte", "type_incorrect", "non_localisee"}


def test_evaluation_atteint_le_critere_L1_et_detaille_ses_erreurs():
    r = evaluer(n=20, graine=5000)

    assert r["paires"] == 20
    assert r["paires_avec_degradation"] == 15 and r["paires_sans_degradation"] == 5
    assert r["critere_L1_8_sur_10_atteint"] is True
    assert r["taux_localisation"] >= 0.8

    erreurs = r["erreurs"]
    assert {e["erreur"] for e in erreurs} <= NATURES
    assert all(5000 <= e["graine"] < 5020 for e in erreurs)

    # Chaque dégradation ratée apparaît une fois dans le détail des erreurs.
    ratees = [e for e in erreurs if e["erreur"] == "non_localisee"
              or (e["erreur"] == "abstention" and e["attendu"] in TYPES_TESTES)]
    detectees = round(r["taux_localisation"] * r["paires_avec_degradation"])
    assert len(ratees) == r["paires_avec_degradation"] - detectees

    # Une erreur de type porte ce qui était attendu et ce que le modèle a répondu.
    for e in erreurs:
        if e["erreur"] == "type_incorrect":
            assert e["attendu"] in TYPES_TESTES and e["obtenu"] != e["attendu"]
            assert 0.0 <= e["confiance"] <= 1.0


def test_evaluation_sans_erreur_renvoie_une_liste_vide():
    r = evaluer(n=1, graine=5000)  # une seule paire, sans dégradation nouvelle
    assert r["paires_sans_degradation"] == 1
    assert r["taux_fausses_alertes"] == 0.0
    assert r["erreurs"] == []
