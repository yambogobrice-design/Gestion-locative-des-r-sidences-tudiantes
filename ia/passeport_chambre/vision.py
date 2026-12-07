"""Vision par ordinateur (US13) : comparaison d'une paire de photos d'une même zone.

Chaîne de traitement, sur CPU et sans modèle entraîné :

1. chargement et contrôle de qualité (photo manquante, illisible, floue, mal exposée) ;
2. recalage de la photo de sortie sur la photo d'entrée (points ORB + homographie RANSAC) ;
3. normalisation photométrique (écart d'éclairage entre les deux visites) ;
4. carte des différences en luminance et en couleur (espace Lab), tolérante à un
   léger décalage résiduel ;
5. extraction des zones modifiées, fusion des fragments voisins (une dégradation =
   un constat), type indicatif, gravité et indice de confiance.

Un défaut déjà visible sur la photo d'entrée ne produit pas de différence : il
n'est donc pas relevé comme nouvelle dégradation.

Ce module ne connaît aucun montant : le calcul financier est dans ``retenue.py``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

VERSION_MODELE = "cv-diff-0.1"

# Statuts d'une paire
ANALYSEE = "ANALYSEE"
A_VERIFIER = "A_VERIFIER"

# Raisons d'un statut A_VERIFIER au niveau d'une paire
PHOTO_MANQUANTE = "PHOTO_MANQUANTE"
PHOTO_ILLISIBLE = "PHOTO_ILLISIBLE"
PHOTO_FLOUE = "PHOTO_FLOUE"
EXPOSITION_INADAPTEE = "EXPOSITION_INADAPTEE"
CLICHES_NON_COMPARABLES = "CLICHES_NON_COMPARABLES"
CHANGEMENT_TROP_ETENDU = "CHANGEMENT_TROP_ETENDU"


@dataclass(frozen=True)
class ParametresVision:
    """Seuils de l'analyse. Valeurs calibrées sur le jeu fictif ; à revoir sur des photos réelles."""

    largeur_travail: int = 800
    # Qualité des clichés
    nettete_min: float = 40.0          # variance du laplacien (niveaux de gris)
    luminosite_min: float = 40.0
    luminosite_max: float = 225.0
    # Recalage
    orb_points: int = 4000
    ratio_lowe: float = 0.75
    inliers_min: int = 40
    ratio_inliers_min: float = 0.30
    recouvrement_min: float = 0.70
    # Différences
    seuil_luminance: float = 30.0      # écart de L (0-255) jugé significatif
    seuil_chroma: float = 14.0         # écart de couleur (a, b) jugé significatif
    tolerance_px: int = 2              # décalage résiduel toléré après recalage
    surface_min: float = 0.0005        # part minimale de l'image pour un constat
    longueur_min: float = 0.06         # longueur minimale (part de la diagonale) d'une rayure
    marge_fusion: float = 0.015        # distance de fusion des fragments (part de la diagonale)
    changement_max: float = 0.20       # au-delà, les clichés sont jugés non comparables
    confiance_min: float = 0.55        # en dessous, le constat est A_VERIFIER


@dataclass
class Region:
    """Zone modifiée relevée sur une paire (constat brut, sans montant)."""

    bbox_entree_px: tuple[int, int, int, int]       # x, y, l, h dans l'image d'entrée de travail
    bbox_entree: dict                                # normalisée (0-1) sur la photo d'entrée
    bbox_sortie: dict                                # normalisée (0-1) sur la photo de sortie
    surface_relative: float
    type: str
    gravite: str
    confiance: float
    pres_du_bord: bool
    mesures: dict


@dataclass
class ResultatPaire:
    statut: str
    raisons: list[str] = field(default_factory=list)
    details: list[str] = field(default_factory=list)
    qualite: dict = field(default_factory=dict)
    regions: list[Region] = field(default_factory=list)
    # Données internes (non sérialisées) utiles au dédoublonnage et aux annotations
    image_entree: np.ndarray | None = None
    image_sortie: np.ndarray | None = None
    homographie: np.ndarray | None = None  # sortie -> entrée, images de travail


# ---------------------------------------------------------------------------
# Chargement et qualité
# ---------------------------------------------------------------------------

def charger_image(source) -> tuple[np.ndarray | None, str | None]:
    """Charge une image depuis un chemin, des octets ou un tableau numpy (BGR).

    Renvoie ``(image, None)`` ou ``(None, raison)``. L'orientation EXIF est
    appliquée par OpenCV lors du décodage.
    """
    if source is None:
        return None, PHOTO_MANQUANTE
    if isinstance(source, np.ndarray):
        img = source
    elif isinstance(source, (bytes, bytearray, memoryview)):
        if len(source) == 0:
            return None, PHOTO_MANQUANTE
        img = cv2.imdecode(np.frombuffer(source, dtype=np.uint8), cv2.IMREAD_COLOR)
    else:
        chemin = Path(source)
        if not chemin.is_file():
            return None, PHOTO_MANQUANTE
        # np.fromfile + imdecode : fonctionne avec les chemins accentués sous Windows
        img = cv2.imdecode(np.fromfile(str(chemin), dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None or img.size == 0 or img.dtype != np.uint8:
        return None, PHOTO_ILLISIBLE
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    elif img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    if min(img.shape[:2]) < 64:
        return None, PHOTO_ILLISIBLE
    return img, None


def redimensionner(img: np.ndarray, largeur: int) -> np.ndarray:
    h, w = img.shape[:2]
    if w == largeur:
        return img
    hauteur = max(1, round(h * largeur / w))
    interp = cv2.INTER_AREA if w > largeur else cv2.INTER_LINEAR
    return cv2.resize(img, (largeur, hauteur), interpolation=interp)


def mesurer_qualite(img: np.ndarray) -> tuple[float, float]:
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    nettete = float(cv2.Laplacian(gris, cv2.CV_64F).var())
    luminosite = float(gris.mean())
    return nettete, luminosite


# ---------------------------------------------------------------------------
# Recalage
# ---------------------------------------------------------------------------

def _gris_egalise(img: np.ndarray) -> np.ndarray:
    gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gris)


def estimer_homographie(reference: np.ndarray, image: np.ndarray, p: ParametresVision) -> tuple[np.ndarray | None, dict]:
    """Homographie qui projette ``image`` sur ``reference`` (ou None si non fiable)."""
    infos = {"points_apparies": 0, "ratio_inliers": 0.0, "recouvrement": 0.0}
    orb = cv2.ORB_create(nfeatures=p.orb_points)
    kr, dr = orb.detectAndCompute(_gris_egalise(reference), None)
    ki, di = orb.detectAndCompute(_gris_egalise(image), None)
    if dr is None or di is None or len(kr) < p.inliers_min or len(ki) < p.inliers_min:
        return None, infos
    correspondances = cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(di, dr, k=2)
    bons = [c[0] for c in correspondances if len(c) == 2 and c[0].distance < p.ratio_lowe * c[1].distance]
    if len(bons) < p.inliers_min:
        infos["points_apparies"] = len(bons)
        return None, infos
    src = np.float32([ki[m.queryIdx].pt for m in bons]).reshape(-1, 1, 2)
    dst = np.float32([kr[m.trainIdx].pt for m in bons]).reshape(-1, 1, 2)
    cv2.setRNGSeed(13)  # RANSAC déterministe : même entrée, même JSON
    H, masque = cv2.findHomography(src, dst, cv2.RANSAC, 4.0, maxIters=5000, confidence=0.995)
    if H is None or masque is None:
        return None, infos
    inliers = int(masque.sum())
    infos["points_apparies"] = inliers
    infos["ratio_inliers"] = round(inliers / len(bons), 3)
    det = float(H[0, 0] * H[1, 1] - H[0, 1] * H[1, 0])
    perspective = max(abs(float(H[2, 0])), abs(float(H[2, 1])))
    h, w = reference.shape[:2]
    couverture = cv2.warpPerspective(np.ones(image.shape[:2], np.uint8), H, (w, h), flags=cv2.INTER_NEAREST)
    infos["recouvrement"] = round(float(couverture.mean()), 3)
    plausible = 0.5 < det < 2.0 and perspective < 0.002
    if (inliers < p.inliers_min or infos["ratio_inliers"] < p.ratio_inliers_min
            or infos["recouvrement"] < p.recouvrement_min or not plausible):
        return None, infos
    return H, infos


# ---------------------------------------------------------------------------
# Différences et régions
# ---------------------------------------------------------------------------

def _normaliser_photometrie(lab_e: np.ndarray, lab_s: np.ndarray, valide: np.ndarray) -> np.ndarray:
    """Aligne la luminance (gain + décalage robustes) et la teinte moyenne de la sortie sur l'entrée."""
    lab_s = lab_s.copy()
    for c in range(3):
        e, s = lab_e[..., c][valide], lab_s[..., c][valide]
        if c == 0:
            e10, e50, e90 = np.percentile(e, (10, 50, 90))
            s10, s50, s90 = np.percentile(s, (10, 50, 90))
            gain = float(np.clip((e90 - e10) / max(s90 - s10, 1.0), 0.5, 2.0))
            lab_s[..., 0] = (lab_s[..., 0] - s50) * gain + e50
        else:
            lab_s[..., c] += float(np.median(e) - np.median(s))
    return lab_s


def _ecart_tolerant(e: np.ndarray, s: np.ndarray, noyau: np.ndarray) -> np.ndarray:
    """|s - e| en ignorant les écarts expliqués par un décalage de quelques pixels."""
    e_max = cv2.dilate(e, noyau)
    e_min = cv2.erode(e, noyau)
    return np.maximum(s - e_max, 0) + np.maximum(e_min - s, 0)


def _classer_type(allongement: float, remplissage: float, l_coeur: float, chroma_coeur: float,
                  contraste_c: float, variation_l: float, p: ParametresVision) -> str:
    """Type indicatif, par règles simples (pas d'apprentissage).

    ``l_coeur`` et ``chroma_coeur`` décrivent le quart le plus sombre de la zone sur
    la photo de sortie : un trou a un cœur très sombre et sans couleur.
    """
    if allongement >= 6.0 or (allongement >= 4.0 and remplissage <= 0.65):
        return "rayure_fissure"
    if l_coeur < 70 and chroma_coeur < 15 and variation_l < -40:
        return "trou_casse"
    if contraste_c >= 0.8 * p.seuil_chroma or variation_l < 0:
        return "tache"
    return "autre"


def _classer_gravite(type_degradation: str, surface: float, longueur_relative: float) -> str:
    if type_degradation == "rayure_fissure":
        return "LEGERE" if longueur_relative < 0.12 else "MOYENNE" if longueur_relative < 0.25 else "IMPORTANTE"
    return "LEGERE" if surface < 0.004 else "MOYENNE" if surface < 0.015 else "IMPORTANTE"


def _bbox_normalisee(x: float, y: float, lg: float, h: float, largeur: int, hauteur: int) -> dict:
    x0, y0 = max(0.0, x), max(0.0, y)
    x1, y1 = min(float(largeur), x + lg), min(float(hauteur), y + h)
    return {
        "x": round(x0 / largeur, 4),
        "y": round(y0 / hauteur, 4),
        "largeur": round(max(0.0, x1 - x0) / largeur, 4),
        "hauteur": round(max(0.0, y1 - y0) / hauteur, 4),
    }


def projeter_bbox(bbox_px: tuple[int, int, int, int], H: np.ndarray) -> tuple[float, float, float, float]:
    x, y, lg, h = bbox_px
    coins = np.float32([[x, y], [x + lg, y], [x + lg, y + h], [x, y + h]]).reshape(-1, 1, 2)
    proj = cv2.perspectiveTransform(coins, H).reshape(-1, 2)
    x0, y0 = proj.min(axis=0)
    x1, y1 = proj.max(axis=0)
    return float(x0), float(y0), float(x1 - x0), float(y1 - y0)


def _extraire_regions(entree: np.ndarray, sortie_alignee: np.ndarray, valide: np.ndarray,
                      H: np.ndarray, taille_sortie: tuple[int, int], ratio_inliers: float,
                      p: ParametresVision) -> tuple[list[Region], float]:
    h, w = entree.shape[:2]
    diag = float(np.hypot(w, h))
    valide = cv2.erode(valide.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    aire_valide = float(valide.sum())
    if aire_valide < 0.5 * w * h:
        return [], 1.0

    lab_e = cv2.cvtColor(cv2.GaussianBlur(entree, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    lab_s_brut = cv2.cvtColor(cv2.GaussianBlur(sortie_alignee, (5, 5), 0), cv2.COLOR_BGR2LAB).astype(np.float32)
    noyau = np.ones((2 * p.tolerance_px + 1, 2 * p.tolerance_px + 1), np.uint8)

    def _scores(reference_photometrique: np.ndarray):
        lab_s = _normaliser_photometrie(lab_e, lab_s_brut, reference_photometrique)
        d_l = _ecart_tolerant(lab_e[..., 0], lab_s[..., 0], noyau)
        d_a = _ecart_tolerant(lab_e[..., 1], lab_s[..., 1], noyau)
        d_b = _ecart_tolerant(lab_e[..., 2], lab_s[..., 2], noyau)
        d_c = np.sqrt(d_a ** 2 + d_b ** 2)
        score = cv2.medianBlur(np.maximum(d_l / p.seuil_luminance, d_c / p.seuil_chroma).astype(np.float32), 3)
        return lab_s, d_l, d_c, score

    # Deux passes : l'éclairage est ré-estimé en excluant les zones modifiées, pour
    # qu'une grande dégradation ne fausse pas la normalisation du reste de l'image.
    _, _, _, score = _scores(valide)
    stable = valide & ~cv2.dilate((score > 1.0).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    if stable.sum() > 0.3 * aire_valide:
        lab_s, d_l, d_c, score = _scores(stable)
    else:
        lab_s, d_l, d_c, score = _scores(valide)
    variation = lab_s[..., 0] - lab_e[..., 0]

    masque = ((score > 1.0) & valide).astype(np.uint8)
    masque = cv2.morphologyEx(masque, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    masque &= valide.astype(np.uint8)
    part_changement = float(masque.sum()) / aire_valide

    rayon = max(1, int(p.marge_fusion * diag))
    groupes = cv2.dilate(masque, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rayon + 1, 2 * rayon + 1)))
    # Fusion des fragments dont les boîtes se chevauchent : une dégradation = un constat
    for _ in range(4):
        n, etiquettes, stats, _ = cv2.connectedComponentsWithStats(groupes, connectivity=8)
        boites = np.zeros_like(groupes)
        for g in range(1, n):
            x, y, lg, hh = stats[g, :4]
            boites[y:y + hh, x:x + lg] = 1
        n_fusion = cv2.connectedComponents(boites, connectivity=8)[0]
        groupes = boites
        if n_fusion == n:
            break
    n, etiquettes = cv2.connectedComponents(groupes, connectivity=8)
    hors_champ = ~valide
    regions: list[Region] = []
    sw, sh = taille_sortie
    H_inv = np.linalg.inv(H)
    for g in range(1, n):
        pixels = (etiquettes == g) & (masque > 0)
        npx = int(pixels.sum())
        if npx == 0:
            continue
        ys, xs = np.nonzero(pixels)
        surface = npx / aire_valide
        (_, _), (rw, rh), _ = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))
        longueur, epaisseur = max(rw, rh, 1.0), max(min(rw, rh), 1.0)
        longueur_relative = longueur / diag
        if surface < p.surface_min and not (longueur_relative >= p.longueur_min and surface >= p.surface_min / 4):
            continue
        allongement = longueur / epaisseur
        remplissage = npx / max(rw * rh, 1.0)
        contraste_l = float(d_l[pixels].mean())
        contraste_c = float(d_c[pixels].mean())
        variation_l = float(variation[pixels].mean())
        l_sortie = lab_s[..., 0][pixels]
        coeur = l_sortie <= np.percentile(l_sortie, 25)
        l_coeur = float(l_sortie[coeur].mean())
        chroma_coeur = float(np.hypot(lab_s[..., 1][pixels][coeur] - 128, lab_s[..., 2][pixels][coeur] - 128).mean())
        marge = float(score[pixels].mean())

        type_degradation = _classer_type(allongement, remplissage, l_coeur, chroma_coeur, contraste_c, variation_l, p)
        gravite = _classer_gravite(type_degradation, surface, longueur_relative)

        x0, y0 = int(xs.min()), int(ys.min())
        bbox_px = (x0, y0, int(xs.max()) - x0 + 1, int(ys.max()) - y0 + 1)
        bx0, by0 = max(0, x0 - 4), max(0, y0 - 4)
        pres_du_bord = bool(hors_champ[by0:y0 + bbox_px[3] + 4, bx0:x0 + bbox_px[2] + 4].any())

        c_contraste = float(np.clip((marge - 1.0) / 1.5, 0.0, 1.0))
        c_recalage = float(np.clip((ratio_inliers - p.ratio_inliers_min) / 0.4, 0.0, 1.0))
        c_taille = float(np.clip(surface / (3 * p.surface_min), 0.0, 1.0))
        confiance = 0.5 * c_contraste + 0.3 * c_recalage + 0.2 * c_taille
        if pres_du_bord:
            confiance *= 0.6

        regions.append(Region(
            bbox_entree_px=bbox_px,
            bbox_entree=_bbox_normalisee(*bbox_px, w, h),
            bbox_sortie=_bbox_normalisee(*projeter_bbox(bbox_px, H_inv), sw, sh),
            surface_relative=round(surface, 5),
            type=type_degradation,
            gravite=gravite,
            confiance=round(confiance, 2),
            pres_du_bord=pres_du_bord,
            mesures={
                "contraste_luminance": round(contraste_l, 1),
                "contraste_couleur": round(contraste_c, 1),
                "variation_luminance": round(variation_l, 1),
                "allongement": round(allongement, 1),
            },
        ))
    regions.sort(key=lambda r: (r.bbox_entree_px[1], r.bbox_entree_px[0]))
    return regions, part_changement


# ---------------------------------------------------------------------------
# Point d'entrée de la vision
# ---------------------------------------------------------------------------

def analyser_paire(entree, sortie, parametres: ParametresVision | None = None) -> ResultatPaire:
    """Compare la photo d'entrée et la photo de sortie d'une même zone."""
    p = parametres or ParametresVision()
    img_e, raison_e = charger_image(entree)
    img_s, raison_s = charger_image(sortie)
    if raison_e or raison_s:
        res = ResultatPaire(statut=A_VERIFIER)
        for nom, raison in (("entrée", raison_e), ("sortie", raison_s)):
            if raison:
                res.raisons.append(raison)
                res.details.append(f"photo de {nom} : {'absente' if raison == PHOTO_MANQUANTE else 'illisible'}")
        res.raisons = sorted(set(res.raisons))
        return res

    img_e = redimensionner(img_e, p.largeur_travail)
    img_s = redimensionner(img_s, p.largeur_travail)
    res = ResultatPaire(statut=ANALYSEE, image_entree=img_e, image_sortie=img_s)
    nettete_e, lum_e = mesurer_qualite(img_e)
    nettete_s, lum_s = mesurer_qualite(img_s)
    res.qualite = {
        "nettete_entree": round(nettete_e, 1), "nettete_sortie": round(nettete_s, 1),
        "luminosite_entree": round(lum_e, 1), "luminosite_sortie": round(lum_s, 1),
    }
    for nom, nettete, lum in (("entrée", nettete_e, lum_e), ("sortie", nettete_s, lum_s)):
        if nettete < p.nettete_min:
            res.raisons.append(PHOTO_FLOUE)
            res.details.append(f"photo de {nom} floue (netteté {nettete:.0f} < {p.nettete_min:.0f})")
        if not p.luminosite_min <= lum <= p.luminosite_max:
            res.raisons.append(EXPOSITION_INADAPTEE)
            res.details.append(f"photo de {nom} trop sombre ou surexposée (luminosité {lum:.0f})")
    if res.raisons:
        res.statut = A_VERIFIER
        res.raisons = sorted(set(res.raisons))
        return res

    H, infos = estimer_homographie(img_e, img_s, p)
    res.qualite.update(infos)
    if H is None:
        res.statut = A_VERIFIER
        res.raisons = [CLICHES_NON_COMPARABLES]
        res.details.append("cadrages trop différents : la photo de sortie ne peut pas être recalée sur la photo d'entrée")
        return res
    res.homographie = H

    h, w = img_e.shape[:2]
    sortie_alignee = cv2.warpPerspective(img_s, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    valide = cv2.warpPerspective(np.ones(img_s.shape[:2], np.uint8), H, (w, h), flags=cv2.INTER_NEAREST) > 0
    regions, part = _extraire_regions(img_e, sortie_alignee, valide, H,
                                      (img_s.shape[1], img_s.shape[0]), infos["ratio_inliers"], p)
    res.qualite["part_changement"] = round(part, 4)
    if part > p.changement_max:
        res.statut = A_VERIFIER
        res.raisons = [CHANGEMENT_TROP_ETENDU]
        res.details.append(f"{part:.0%} de l'image a changé : éclairage, objets déplacés ou zone différente")
        return res
    res.regions = regions
    return res


# ---------------------------------------------------------------------------
# Annotation visuelle (démonstration, écran concierge)
# ---------------------------------------------------------------------------

COULEURS_STATUT = {
    "NOUVELLE": (0, 0, 220),
    "A_VERIFIER": (0, 165, 255),
    "PREEXISTANT": (200, 120, 0),
    "DOUBLON": (160, 160, 160),
    "REJETE": (120, 120, 120),
}


def dessiner_constats(image: np.ndarray, constats: list[dict]) -> np.ndarray:
    """Encadre les constats (bbox_sortie normalisée) sur la photo de sortie."""
    out = image.copy()
    h, w = out.shape[:2]
    for c in constats:
        b = c.get("bbox_sortie")
        if not b:
            continue
        x0, y0 = int(b["x"] * w), int(b["y"] * h)
        x1, y1 = int((b["x"] + b["largeur"]) * w), int((b["y"] + b["hauteur"]) * h)
        couleur = COULEURS_STATUT.get(c.get("statut"), (0, 0, 220))
        cv2.rectangle(out, (x0, y0), (x1, y1), couleur, 2)
        texte = f"{c['id']} {c['type']} {c['gravite']} ({c['statut']})"
        cv2.putText(out, texte, (x0, max(14, y0 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, couleur, 1, cv2.LINE_AA)
    return out


def enregistrer_image(chemin: str | Path, image: np.ndarray) -> None:
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    ok, tampon = cv2.imencode(chemin.suffix or ".jpg", image)
    if not ok:
        raise ValueError(f"encodage impossible : {chemin}")
    tampon.tofile(str(chemin))
