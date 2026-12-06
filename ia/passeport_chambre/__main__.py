"""Commandes du Passeport intelligent de chambre (US13).

    python -m passeport_chambre demo [--dossier resultats_demo]
    python -m passeport_chambre analyser --manifeste manifeste.json [--annotations DOSSIER]
    python -m passeport_chambre analyser --zone mur_lit --entree e.jpg --sortie s.jpg
    python -m passeport_chambre evaluer [--n 40]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import synthetique as s
from .analyse import analyser_etat_des_lieux
from .bareme import charger_bareme
from .evaluation import evaluer
from .retenue import ErreurMetier, appliquer_corrections, valider_retenue
from .vision import enregistrer_image


def _json(donnees) -> str:
    return json.dumps(donnees, ensure_ascii=False, indent=2)


def _ecrire(chemin: Path, donnees) -> None:
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(_json(donnees) + "\n", encoding="utf-8")


def charger_manifeste(chemin: str | Path) -> tuple[list[dict], str]:
    """Lit un manifeste JSON ; les chemins de photos sont relatifs au manifeste."""
    chemin = Path(chemin)
    donnees = json.loads(chemin.read_text(encoding="utf-8"))
    base = chemin.parent
    paires = []
    for p in donnees["paires"]:
        paires.append({
            "zone": p["zone"],
            "entree": str(base / p["entree"]) if p.get("entree") else None,
            "sortie": str(base / p["sortie"]) if p.get("sortie") else None,
            "defauts_preexistants": p.get("defauts_preexistants", []),
        })
    return paires, str(donnees.get("caution_versee_fcfa", "50000.00"))


def _resume(titre: str, r: dict) -> str:
    lignes = [f"--- {titre} ---", f"statut                 : {r['statut']}"]
    for c in r["constats"]:
        lignes.append(f"  {c['id']:<14} {c['statut']:<11} {c['type']:<15} {c['gravite']:<10} "
                      f"{c['montant_fcfa']:>9} FCFA {'(facturé)' if c['pris_en_compte'] else ''}")
    for z in r["zones_a_verifier"]:
        lignes.append(f"  à vérifier : {z['zone']} (paire {z['paire']}) {', '.join(z['raisons'])}")
    lignes += [
        f"retenue brute          : {r['retenue_brute_fcfa']} FCFA",
        f"retenue proposée       : {r['retenue_proposee_fcfa']} FCFA (plafonnée : {r['plafonnement_applique']})",
        f"restitution proposée   : {r['restitution_proposee_fcfa']} FCFA",
    ]
    if r.get("validation"):
        v = r["validation"]
        lignes.append(f"VALIDÉE par la DSG     : retenue {v['retenue_validee_fcfa']} / "
                      f"restitution {v['restitution_validee_fcfa']} FCFA")
    return "\n".join(lignes)


def commande_demo(args) -> int:
    """Génère des photos fictives d'une chambre, analyse, corrige (concierge) et valide (DSG)."""
    dossier = Path(args.dossier)
    photos = dossier / "photos"
    scenario = [
        # zone, graine, nouvelles dégradations, défauts déjà présents, nb d'angles, défaut consigné à l'entrée
        ("mur_lit", 11, [("trou_casse", (0.64, 0.40), 1.0), ("tache", (0.36, 0.52), 1.0)], [], 1, False),
        ("bureau", 12, [], [("tache", (0.50, 0.45), 1.2)], 1, False),
        ("porte", 13, [("rayure_fissure", (0.50, 0.45), 1.2)], [], 2, False),
        ("armoire", 14, [("trou_casse", (0.45, 0.50), 1.0)], [], 1, True),
        ("fenetre", 15, [], [], 1, False),
    ]
    manifeste = {"caution_versee_fcfa": args.caution, "paires": []}
    for zone, graine, nouvelles, preexistantes, n, consigne in scenario:
        gen = s.generer_zone(graine, nouvelles=nouvelles, preexistantes=preexistantes, n_paires=n)
        for j, paire in enumerate(gen["paires"]):
            nom_e, nom_s = f"photos/{zone}_{j}_entree.jpg", f"photos/{zone}_{j}_sortie.jpg"
            enregistrer_image(dossier / nom_e, paire["entree"])
            entree_manifeste = {"zone": zone, "entree": nom_e, "sortie": nom_s, "defauts_preexistants": []}
            if zone == "fenetre":
                entree_manifeste["sortie"] = None  # photo de sortie oubliée
            else:
                enregistrer_image(dossier / nom_s, paire["sortie"])
            if consigne:
                b = gen["verite"][j][0]["bbox_entree"]
                entree_manifeste["defauts_preexistants"].append({
                    "description": "trou dans la porte d'armoire, noté sur la fiche d'entrée",
                    "bbox": {"x": round(b["x"] - 0.01, 4), "y": round(b["y"] - 0.01, 4),
                             "largeur": round(b["largeur"] + 0.02, 4), "hauteur": round(b["hauteur"] + 0.02, 4)},
                })
            manifeste["paires"].append(entree_manifeste)
    _ecrire(dossier / "manifeste.json", manifeste)

    paires, caution = charger_manifeste(dossier / "manifeste.json")
    bareme = charger_bareme(args.bareme)
    analyse = analyser_etat_des_lieux(paires, caution, bareme, dossier_annotations=dossier / "annotations")
    _ecrire(dossier / "1_analyse.json", analyse)

    # Corrections du concierge : la zone sans photo de sortie est contrôlée sur place ;
    # les constats incertains sont tranchés (ici confirmés pour la démonstration).
    corrections = [{"action": "VALIDER_ZONE", "zone": z["zone"], "paire": z["paire"],
                    "commentaire": "contrôlée sur place : aucune dégradation"}
                   for z in analyse["zones_a_verifier"] if z["niveau"] == "ZONE"]
    corrections += [{"action": "CONFIRMER", "constat_id": z["constat_id"], "commentaire": "confirmé sur place"}
                    for z in analyse["zones_a_verifier"] if z["niveau"] == "CONSTAT"]
    corrigee = appliquer_corrections(analyse, corrections, bareme)
    _ecrire(dossier / "2_apres_corrections_concierge.json", corrigee)

    validee = valider_retenue(corrigee)
    _ecrire(dossier / "3_validation_dsg.json", validee)

    print(_json(analyse))
    print()
    print(_resume("1. Analyse automatique", analyse))
    print(_resume("2. Après corrections du concierge", corrigee))
    print(_resume("3. Validation du gestionnaire DSG", validee))
    print(f"\nFichiers écrits dans : {dossier.resolve()}")
    return 0


def commande_analyser(args) -> int:
    if args.manifeste:
        paires, caution = charger_manifeste(args.manifeste)
        if args.caution:
            caution = args.caution
    elif args.entree or args.sortie:
        paires = [{"zone": args.zone, "entree": args.entree, "sortie": args.sortie}]
        caution = args.caution or "50000.00"
    else:
        print("indiquer --manifeste, ou --entree et --sortie", file=sys.stderr)
        return 2
    resultat = analyser_etat_des_lieux(paires, caution, charger_bareme(args.bareme),
                                       dossier_annotations=args.annotations)
    if args.sortie_json:
        _ecrire(Path(args.sortie_json), resultat)
    print(_json(resultat))
    return 0


def commande_evaluer(args) -> int:
    print(_json(evaluer(n=args.n, graine=args.graine)))
    return 0


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(prog="python -m passeport_chambre",
                                     description="ResiGest US13 : Passeport intelligent de chambre")
    sous = parser.add_subparsers(dest="commande", required=True)

    d = sous.add_parser("demo", help="démonstration complète sur des photos fictives")
    d.add_argument("--dossier", default="resultats_demo")
    d.add_argument("--caution", default="50000.00")
    d.add_argument("--bareme", default=None, help="barème JSON (fictif par défaut)")
    d.set_defaults(fonction=commande_demo)

    a = sous.add_parser("analyser", help="analyser des photos locales")
    a.add_argument("--manifeste", help="JSON : caution_versee_fcfa et liste des paires")
    a.add_argument("--zone", default="zone")
    a.add_argument("--entree")
    a.add_argument("--sortie")
    a.add_argument("--caution", default=None)
    a.add_argument("--bareme", default=None)
    a.add_argument("--annotations", default=None, help="dossier des photos de sortie annotées")
    a.add_argument("--sortie-json", default=None)
    a.set_defaults(fonction=commande_analyser)

    e = sous.add_parser("evaluer", help="mesure sur un jeu fictif généré avec vérité terrain")
    e.add_argument("--n", type=int, default=40)
    e.add_argument("--graine", type=int, default=1000)
    e.set_defaults(fonction=commande_evaluer)

    args = parser.parse_args(argv)
    try:
        return args.fonction(args)
    except ErreurMetier as exc:
        print(_json(exc.to_dict()), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
