"""Photos FICTIVES d'une zone de chambre, avec vérité terrain (démo, tests, évaluation).

Aucune photo réelle ni donnée personnelle : une « scène » (pan de mur avec cadre,
étagère, prise, carrelage) est générée, puis « photographiée » deux fois avec un
cadrage, un éclairage et un bruit différents. Les dégradations sont dessinées dans
la scène ; leur position est connue sur chaque photo.
"""
from __future__ import annotations

import string

import cv2
import numpy as np

SCENE_L, SCENE_H = 1120, 840
PHOTO_L, PHOTO_H = 960, 720


def generer_scene(graine: int) -> np.ndarray:
    rng = np.random.default_rng(graine)
    base = np.array([rng.uniform(170, 215), rng.uniform(190, 225), rng.uniform(205, 235)], np.float32)
    img = np.empty((SCENE_H, SCENE_L, 3), np.float32)
    img[:] = base
    # Variations lentes (éclairage du mur) et crépi
    lent = cv2.resize(rng.normal(0, 1, (6, 8)).astype(np.float32), (SCENE_L, SCENE_H), interpolation=cv2.INTER_CUBIC)
    crepi = cv2.resize(rng.normal(0, 1, (SCENE_H // 6, SCENE_L // 6)).astype(np.float32), (SCENE_L, SCENE_H))
    img += (8 * lent + 7 * crepi)[..., None]
    img = np.clip(img, 0, 255).astype(np.uint8)

    # Carrelage en bas du mur
    y_carrelage = int(SCENE_H * rng.uniform(0.72, 0.8))
    cote = int(rng.integers(55, 80))
    for y in range(y_carrelage, SCENE_H, cote):
        for x in range(0, SCENE_L, cote):
            teinte = int(rng.integers(150, 230))
            cv2.rectangle(img, (x, y), (x + cote - 3, y + cote - 3), (teinte, teinte - 10, teinte - 25), -1)
    cv2.line(img, (0, y_carrelage - 4), (SCENE_L, y_carrelage - 4), (70, 80, 95), 6)

    # Éléments structurants : cadres, étagère, prise, affiche avec texte
    for _ in range(int(rng.integers(5, 8))):
        lg, h = int(rng.integers(70, 220)), int(rng.integers(50, 170))
        x, y = int(rng.integers(10, SCENE_L - lg - 10)), int(rng.integers(10, max(11, y_carrelage - h - 10)))
        couleur = tuple(int(v) for v in rng.integers(30, 220, 3))
        cv2.rectangle(img, (x, y), (x + lg, y + h), couleur, -1)
        cv2.rectangle(img, (x, y), (x + lg, y + h), (25, 25, 25), 3)
        for _ in range(int(rng.integers(3, 9))):
            lettres = "".join(rng.choice(list(string.ascii_uppercase + string.digits), int(rng.integers(3, 8))))
            px, py = x + int(rng.integers(4, max(5, lg - 30))), y + int(rng.integers(15, max(16, h - 4)))
            cv2.putText(img, lettres, (px, py), cv2.FONT_HERSHEY_SIMPLEX, float(rng.uniform(0.4, 0.8)),
                        tuple(int(v) for v in rng.integers(0, 255, 3)), 1, cv2.LINE_AA)
    for _ in range(int(rng.integers(15, 30))):
        c = (int(rng.integers(0, SCENE_L)), int(rng.integers(0, y_carrelage)))
        cv2.circle(img, c, int(rng.integers(2, 6)), tuple(int(v) for v in rng.integers(40, 160, 3)), -1)

    grain = rng.normal(0, 3.5, img.shape)
    return np.clip(img.astype(np.float32) + grain, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------------------
# Dégradations (coordonnées de la scène)
# ---------------------------------------------------------------------------

def _position(rng, position):
    if position is not None:
        return int(position[0] * SCENE_L), int(position[1] * SCENE_H)
    return int(rng.uniform(0.3, 0.7) * SCENE_L), int(rng.uniform(0.3, 0.65) * SCENE_H)


def ajouter_degradation(scene: np.ndarray, type_degradation: str, graine: int,
                        position=None, echelle: float = 1.0) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Dessine une dégradation ; renvoie la scène modifiée et sa boîte (x, y, l, h)."""
    rng = np.random.default_rng(graine)
    img = scene.astype(np.float32)
    cx, cy = _position(rng, position)
    masque = np.zeros(scene.shape[:2], np.float32)

    if type_degradation == "tache":
        ax, ay = int(rng.integers(28, 55) * echelle), int(rng.integers(22, 45) * echelle)
        cv2.ellipse(masque, (cx, cy), (ax, ay), float(rng.uniform(0, 180)), 0, 360, 1.0, -1)
        masque = cv2.GaussianBlur(masque, (0, 0), 4)
        couleur = np.array([rng.uniform(20, 45), rng.uniform(60, 85), rng.uniform(115, 150)], np.float32)
        alpha = float(rng.uniform(0.6, 0.8))
        img = img * (1 - alpha * masque[..., None]) + couleur * (alpha * masque[..., None])
    elif type_degradation == "rayure_fissure":
        longueur = rng.uniform(140, 260) * echelle
        angle = rng.uniform(0, np.pi)
        dx, dy = np.cos(angle) * longueur / 2, np.sin(angle) * longueur / 2
        milieu = (cx + rng.uniform(-8, 8), cy + rng.uniform(-8, 8))
        pts = np.int32([[cx - dx, cy - dy], milieu, [cx + dx, cy + dy]])
        cv2.polylines(masque, [pts], False, 1.0, int(rng.integers(2, 4)), cv2.LINE_AA)
        img = img * (1 - 0.65 * masque[..., None])
    elif type_degradation == "trou_casse":
        rayon = rng.uniform(16, 30) * echelle
        angles = np.sort(rng.uniform(0, 2 * np.pi, 9))
        pts = np.int32([[cx + rayon * rng.uniform(0.7, 1.2) * np.cos(a), cy + rayon * rng.uniform(0.7, 1.2) * np.sin(a)]
                        for a in angles])
        cv2.fillPoly(masque, [pts], 1.0)
        bord = cv2.dilate(masque, np.ones((7, 7), np.uint8)) - masque
        img = img * (1 - bord[..., None]) + 235 * bord[..., None]
        img = img * (1 - masque[..., None]) + 22 * masque[..., None]
        masque = np.maximum(masque, bord)
    else:
        raise ValueError(f"type de dégradation inconnu : {type_degradation}")

    ys, xs = np.nonzero(masque > 0.15)
    bbox = (int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
    return np.clip(img, 0, 255).astype(np.uint8), bbox


# ---------------------------------------------------------------------------
# Prise de vue
# ---------------------------------------------------------------------------

def photographier(scene: np.ndarray, graine: int, decalage: float = 0.02, perspective: float = 0.012,
                  gain: float | None = None, bruit: float = 3.0, flou: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """Prend une « photo » de la scène ; renvoie l'image et l'homographie scène -> photo."""
    rng = np.random.default_rng(graine)
    zoom = rng.uniform(0.93, 0.99)
    pl, ph = PHOTO_L * zoom, PHOTO_H * zoom
    cx = SCENE_L / 2 + rng.uniform(-1, 1) * decalage * SCENE_L
    cy = SCENE_H / 2 + rng.uniform(-1, 1) * decalage * SCENE_H
    src = np.float32([[cx - pl / 2, cy - ph / 2], [cx + pl / 2, cy - ph / 2],
                      [cx + pl / 2, cy + ph / 2], [cx - pl / 2, cy + ph / 2]])
    src += rng.uniform(-1, 1, src.shape).astype(np.float32) * perspective * pl
    dst = np.float32([[0, 0], [PHOTO_L, 0], [PHOTO_L, PHOTO_H], [0, PHOTO_H]])
    H = cv2.getPerspectiveTransform(src, dst)
    photo = cv2.warpPerspective(scene, H, (PHOTO_L, PHOTO_H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    photo = photo.astype(np.float32)
    g = rng.uniform(0.85, 1.12) if gain is None else gain
    teinte = rng.uniform(0.97, 1.03, 3).astype(np.float32)
    photo = photo * g * teinte + rng.uniform(-8, 8)
    photo += rng.normal(0, bruit, photo.shape)
    photo = np.clip(photo, 0, 255).astype(np.uint8)
    if flou > 0:
        photo = cv2.GaussianBlur(photo, (0, 0), flou)
    return photo, H


def bbox_sur_photo(bbox_scene: tuple[int, int, int, int], H: np.ndarray) -> dict:
    """Boîte d'une dégradation projetée sur une photo, normalisée (0-1)."""
    x, y, lg, h = bbox_scene
    coins = np.float32([[x, y], [x + lg, y], [x + lg, y + h], [x, y + h]]).reshape(-1, 1, 2)
    proj = cv2.perspectiveTransform(coins, H).reshape(-1, 2)
    x0, y0 = proj.min(axis=0)
    x1, y1 = proj.max(axis=0)
    return {"x": float(x0 / PHOTO_L), "y": float(y0 / PHOTO_H),
            "largeur": float((x1 - x0) / PHOTO_L), "hauteur": float((y1 - y0) / PHOTO_H)}


def generer_zone(graine: int, nouvelles=(), preexistantes=(), n_paires: int = 1, **options_sortie) -> dict:
    """Génère les paires d'une zone et la vérité terrain.

    :param nouvelles: dégradations apparues pendant l'occupation, ex. ``[("tache", (0.4, 0.4), 1.0)]``
        (type, position relative dans la scène ou None, échelle).
    :param preexistantes: dégradations déjà présentes à l'entrée (visibles sur les deux photos).
    :param n_paires: nombre d'angles de vue (paires entrée/sortie) de la même zone.
    :param options_sortie: options de ``photographier`` pour les photos de sortie (flou, gain...).
    :return: ``{"paires": [{"entree", "sortie"}], "verite": [[{"type", "bbox_entree", "bbox_sortie"}] par paire]}``
    """
    scene = generer_scene(graine)
    for k, (t, pos, ech) in enumerate(preexistantes):
        scene, _ = ajouter_degradation(scene, t, graine * 100 + 50 + k, pos, ech)
    scene_sortie = scene
    boites = []
    for k, (t, pos, ech) in enumerate(nouvelles):
        scene_sortie, b = ajouter_degradation(scene_sortie, t, graine * 100 + k, pos, ech)
        boites.append((t, b))
    paires, verite = [], []
    for j in range(n_paires):
        decal = 0.02 + 0.03 * j  # angles de vue de plus en plus différents
        entree, H_e = photographier(scene, graine * 10 + 2 * j, decalage=decal)
        sortie, H_s = photographier(scene_sortie, graine * 10 + 2 * j + 1, decalage=decal, **options_sortie)
        paires.append({"entree": entree, "sortie": sortie})
        verite.append([{"type": t, "bbox_entree": bbox_sur_photo(b, H_e), "bbox_sortie": bbox_sur_photo(b, H_s)}
                       for t, b in boites])
    return {"paires": paires, "verite": verite}


def iou(a: dict, b: dict) -> float:
    lg = min(a["x"] + a["largeur"], b["x"] + b["largeur"]) - max(a["x"], b["x"])
    h = min(a["y"] + a["hauteur"], b["y"] + b["hauteur"]) - max(a["y"], b["y"])
    inter = max(0.0, lg) * max(0.0, h)
    union = a["largeur"] * a["hauteur"] + b["largeur"] * b["hauteur"] - inter
    return inter / union if union > 0 else 0.0
