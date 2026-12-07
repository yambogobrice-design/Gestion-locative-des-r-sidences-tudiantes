"""Orchestration US13 : photos d'un état des lieux -> constats -> proposition de retenue.

Fonction principale : ``analyser_etat_des_lieux``. Elle n'a besoin ni du backend,
ni de la base de données : les photos sont des chemins locaux, des octets ou des
tableaux numpy. Le résultat est un dictionnaire sérialisable en JSON, stable
(mêmes entrées, même sortie).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import vision
from .bareme import Bareme, charger_bareme
from .retenue import A_VERIFIER, DOUBLON, NOUVELLE, PREEXISTANT, calculer_proposition
from .vision import ParametresVision

SCHEMA_VERSION = "1.0"


@dataclass
class PairePhotos:
    """Photos d'entrée et de sortie d'une même zone de la chambre.

    ``defauts_preexistants`` : défauts consignés dans la fiche d'entrée (US09),
    localisés sur la photo d'entrée par une boîte normalisée
    ``{"x", "y", "largeur", "hauteur"}`` (valeurs entre 0 et 1).
    Plusieurs paires peuvent porter le même nom de zone (plusieurs angles).
    """

    zone: str
    entree: object = None
    sortie: object = None
    defauts_preexistants: list[dict] = field(default_factory=list)


def _vers_paire(p) -> PairePhotos:
    if isinstance(p, PairePhotos):
        paire = p
    elif isinstance(p, dict):
        paire = PairePhotos(zone=p.get("zone", ""), entree=p.get("entree"), sortie=p.get("sortie"),
                            defauts_preexistants=list(p.get("defauts_preexistants") or []))
    else:
        raise TypeError("chaque paire doit être un PairePhotos ou un dict")
    if not paire.zone or not str(paire.zone).strip():
        raise ValueError("chaque paire doit indiquer sa zone (ex. 'mur_lit')")
    paire.zone = str(paire.zone).strip()
    return paire


def _aire(b: dict) -> float:
    return b["largeur"] * b["hauteur"]


def _intersection(a: dict, b: dict) -> float:
    lg = min(a["x"] + a["largeur"], b["x"] + b["largeur"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["hauteur"], b["y"] + b["hauteur"]) - max(a["y"], b["y"])
    return max(0.0, lg) * max(0.0, h)


def _qualifier_preexistant(bbox: dict, defauts: list[dict]) -> tuple[str | None, str | None]:
    """Compare un constat aux défauts consignés à l'entrée.

    - constat contenu dans la zone consignée, de taille comparable : PREEXISTANT ;
    - constat qui recouvre la zone consignée mais nettement plus étendu : A_VERIFIER (aggravation).
    """
    if _aire(bbox) <= 0:
        return None, None
    for d in defauts:
        b = d.get("bbox")
        if not b or _aire(b) <= 0:
            continue
        inter = _intersection(bbox, b)
        part_constat, part_declare = inter / _aire(bbox), inter / _aire(b)
        description = d.get("description") or "défaut consigné à l'entrée"
        if part_constat >= 0.5 and _aire(bbox) <= 1.5 * _aire(b) + 0.002:
            return PREEXISTANT, f"déjà consigné à l'entrée : {description}"
        if part_constat >= 0.3 or part_declare >= 0.5:
            return A_VERIFIER, f"aggravation possible d'un défaut consigné à l'entrée : {description}"
    return None, None


def _bbox_px_dict(bbox_px) -> dict:
    x, y, lg, h = bbox_px
    return {"x": float(x), "y": float(y), "largeur": float(lg), "hauteur": float(h)}


def analyser_etat_des_lieux(
    paires: list,
    caution_versee_fcfa="50000.00",
    bareme: Bareme | None = None,
    parametres: ParametresVision | None = None,
    dossier_annotations: str | Path | None = None,
) -> dict:
    """Analyse les paires de photos d'une chambre et propose une retenue sur caution.

    :param paires: liste de ``PairePhotos`` (ou de dicts équivalents).
    :param caution_versee_fcfa: caution réellement versée (50 000 FCFA par défaut).
    :param bareme: barème des dégradations (barème fictif par défaut).
    :param parametres: seuils de la vision.
    :param dossier_annotations: si fourni, enregistre les photos de sortie annotées.
    :return: proposition JSON (statut PROPOSITION ou A_VERIFIER, jamais appliquée automatiquement).
    """
    bareme = bareme or charger_bareme()
    p = parametres or ParametresVision()
    paires = [_vers_paire(x) for x in paires]
    if not paires:
        raise ValueError("au moins une paire de photos est requise")

    zones: list[dict] = []
    constats: list[dict] = []
    reference_zone: dict[str, object] = {}        # zone -> image d'entrée de référence
    boites_reference: dict[str, list] = {}       # zone -> [(id, n° de paire, bbox px dans le repère de référence)]
    compteur: dict[str, int] = {}
    images_sortie: list = []

    for i, paire in enumerate(paires):
        r = vision.analyser_paire(paire.entree, paire.sortie, p)
        images_sortie.append(r.image_sortie)
        zones.append({
            "zone": paire.zone, "paire": i, "statut": r.statut, "raisons": list(r.raisons),
            "details": list(r.details), "verifiee_par_concierge": False, "qualite": r.qualite,
            "defauts_preexistants": [
                {"description": d.get("description"), "bbox": d.get("bbox")} for d in paire.defauts_preexistants
            ],
        })
        if r.statut != vision.ANALYSEE:
            continue

        # Repère commun d'une zone photographiée sous plusieurs angles (dédoublonnage)
        H_ref = None  # None : la paire est elle-même la référence de la zone
        if paire.zone not in reference_zone:
            reference_zone[paire.zone] = r.image_entree
            boites_reference[paire.zone] = []
            recalable = True
        else:
            H_ref, _ = vision.estimer_homographie(reference_zone[paire.zone], r.image_entree, p)
            recalable = H_ref is not None

        for region in r.regions:
            compteur[paire.zone] = compteur.get(paire.zone, 0) + 1
            cid = f"{paire.zone}-{compteur[paire.zone]:02d}"
            if region.confiance >= p.confiance_min:
                statut, motif = NOUVELLE, "différence nette absente de la photo d'entrée"
            else:
                statut, motif = A_VERIFIER, f"résultat incertain (confiance {region.confiance:.2f})"
                if region.pres_du_bord:
                    motif += ", zone en bord de cadrage"
            doublon_de = None

            s_pre, m_pre = _qualifier_preexistant(region.bbox_entree, paire.defauts_preexistants)
            if s_pre:
                statut, motif = s_pre, m_pre

            if statut in (NOUVELLE, A_VERIFIER):
                if not recalable:
                    if boites_reference[paire.zone]:
                        statut = A_VERIFIER
                        motif = "doublon possible : autre cliché de la même zone, non recalable sur le premier"
                else:
                    boite = _bbox_px_dict(region.bbox_entree_px if H_ref is None
                                          else vision.projeter_bbox(region.bbox_entree_px, H_ref))
                    for autre_id, autre_paire, autre_boite in boites_reference[paire.zone]:
                        if autre_paire == i:
                            continue  # même cliché : les fragments sont déjà fusionnés par la vision
                        inter = _intersection(boite, autre_boite)
                        plus_petite = min(_aire(boite), _aire(autre_boite))
                        union = _aire(boite) + _aire(autre_boite) - inter
                        if plus_petite > 0 and (inter / union >= 0.25 or inter / plus_petite >= 0.5):
                            statut, doublon_de = DOUBLON, autre_id
                            motif = f"même dégradation que {autre_id} (autre cliché de la zone)"
                            break
                    if statut != DOUBLON:
                        boites_reference[paire.zone].append((cid, i, boite))

            constats.append({
                "id": cid, "zone": paire.zone, "paire": i, "source": "VISION", "statut": statut,
                "type": region.type, "gravite": region.gravite, "confiance": region.confiance,
                "bbox_entree": region.bbox_entree, "bbox_sortie": region.bbox_sortie,
                "surface_relative": region.surface_relative, "motif": motif, "doublon_de": doublon_de,
                "corrige_par_concierge": False, "mesures": region.mesures,
            })

    calcul = calculer_proposition(constats, zones, caution_versee_fcfa, bareme)

    avertissements = [
        "Proposition automatique : le concierge peut corriger les constats et le gestionnaire DSG valide la retenue finale.",
        "Comparaison visuelle sans modèle entraîné : type et gravité sont indicatifs.",
    ]
    if bareme.fictif:
        avertissements.insert(1, "Barème FICTIF : montants de démonstration, à remplacer par le barème officiel de la DSG.")

    resultat = {
        "schema_version": SCHEMA_VERSION,
        "user_story": "US13",
        "version_modele": vision.VERSION_MODELE,
        "statut": calcul["statut"],
        "validation_requise": True,
        "caution_versee_fcfa": calcul["caution_versee_fcfa"],
        "bareme": bareme.resume(),
        "constats": calcul["constats"],
        "zones": zones,
        "zones_a_verifier": calcul["zones_a_verifier"],
        "retenue_brute_fcfa": calcul["retenue_brute_fcfa"],
        "plafonnement_applique": calcul["plafonnement_applique"],
        "retenue_proposee_fcfa": calcul["retenue_proposee_fcfa"],
        "restitution_proposee_fcfa": calcul["restitution_proposee_fcfa"],
        "avertissements": avertissements,
        "historique_corrections": [],
        "validation": None,
    }

    if dossier_annotations:
        dossier = Path(dossier_annotations)
        for i, img in enumerate(images_sortie):
            if img is not None:
                a_dessiner = [c for c in resultat["constats"] if c["paire"] == i]
                vision.enregistrer_image(dossier / f"paire{i:02d}_{paires[i].zone}_annotee.jpg",
                                         vision.dessiner_constats(img, a_dessiner))
    return resultat
