"""Évaluation de la vision sur des paires FICTIVES générées avec vérité terrain.

Faute de photos réelles annotées, cette mesure porte uniquement sur le jeu
synthétique : elle vérifie le fonctionnement de la chaîne (critère L1 : la zone
modifiée est surlignée dans au moins 8 cas sur 10), pas la performance sur de
vraies chambres.
"""
from __future__ import annotations

from . import synthetique as s
from .vision import ANALYSEE, ParametresVision, analyser_paire

TYPES_TESTES = ("tache", "rayure_fissure", "trou_casse")


def evaluer(n: int = 40, graine: int = 1000, parametres: ParametresVision | None = None) -> dict:
    """Une paire sur quatre est sans dégradation nouvelle (contrôle des fausses alertes),
    dont la moitié avec un défaut déjà présent à l'entrée."""
    p = parametres or ParametresVision()
    avec, detectes, types_ok = 0, 0, 0
    sans, fausses_alertes = 0, 0
    a_verifier = 0
    for i in range(n):
        g = graine + i
        if i % 4 == 0:
            pre = [("tache", None, 1.0)] if i % 8 == 0 else []
            zone = s.generer_zone(g, nouvelles=[], preexistantes=pre)
            r = analyser_paire(zone["paires"][0]["entree"], zone["paires"][0]["sortie"], p)
            sans += 1
            if r.statut != ANALYSEE:
                a_verifier += 1
            elif any(reg.confiance >= p.confiance_min for reg in r.regions):
                fausses_alertes += 1
            continue
        t = TYPES_TESTES[i % 3]
        zone = s.generer_zone(g, nouvelles=[(t, None, 1.0)])
        verite = zone["verite"][0][0]
        r = analyser_paire(zone["paires"][0]["entree"], zone["paires"][0]["sortie"], p)
        avec += 1
        if r.statut != ANALYSEE:
            a_verifier += 1
            continue
        meilleure = max(r.regions, key=lambda reg: s.iou(reg.bbox_entree, verite["bbox_entree"]), default=None)
        if meilleure is not None and s.iou(meilleure.bbox_entree, verite["bbox_entree"]) >= 0.3:
            detectes += 1
            types_ok += int(meilleure.type == t)
    return {
        "jeu": "synthétique (photos fictives générées)",
        "paires": n,
        "paires_avec_degradation": avec,
        "taux_localisation": round(detectes / avec, 3) if avec else None,
        "critere_L1_8_sur_10_atteint": bool(avec and detectes / avec >= 0.8),
        "exactitude_type_sur_localisees": round(types_ok / detectes, 3) if detectes else None,
        "paires_sans_degradation": sans,
        "taux_fausses_alertes": round(fausses_alertes / sans, 3) if sans else None,
        "paires_a_verifier": a_verifier,
        "seuil_iou": 0.3,
    }
