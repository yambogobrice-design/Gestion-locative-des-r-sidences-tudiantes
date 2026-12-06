"""Barème des dégradations (US13) : montant en FCFA par type et par gravité.

Le barème est un fichier JSON configurable. Tant que la DSG n'a pas fourni
son barème officiel, le module utilise ``bareme_fictif.json``, marqué
``"fictif": true`` ; ce marquage est recopié dans chaque proposition.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

TYPES = ("tache", "rayure_fissure", "trou_casse", "autre")
GRAVITES = ("LEGERE", "MOYENNE", "IMPORTANTE")

CHEMIN_BAREME_FICTIF = Path(__file__).with_name("bareme_fictif.json")

_CENTIME = Decimal("0.01")


def montant_decimal(valeur, champ: str = "montant") -> Decimal:
    """Convertit un montant FCFA (int, str ou Decimal) en Decimal à 2 décimales.

    Les flottants sont refusés : les montants ne passent jamais par un float.
    """
    if isinstance(valeur, bool) or isinstance(valeur, float):
        raise ValueError(f"{champ} : utiliser un entier, une chaîne ou un Decimal, pas un flottant")
    try:
        d = Decimal(str(valeur).strip()) if not isinstance(valeur, Decimal) else valeur
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"{champ} : montant illisible ({valeur!r})") from exc
    if not d.is_finite() or d < 0:
        raise ValueError(f"{champ} : montant négatif ou invalide ({valeur!r})")
    return d.quantize(_CENTIME)


def fcfa(d: Decimal) -> str:
    """Format de sortie du contrat API ResiGest : chaîne décimale à 2 chiffres."""
    return f"{d.quantize(_CENTIME):.2f}"


@dataclass(frozen=True)
class Bareme:
    version: str
    fictif: bool
    source: str
    tarifs: dict  # {type: {gravite: Decimal}}

    def montant(self, type_degradation: str, gravite: str) -> Decimal:
        if type_degradation not in self.tarifs:
            raise ValueError(f"type de dégradation inconnu du barème : {type_degradation!r}")
        if gravite not in self.tarifs[type_degradation]:
            raise ValueError(f"gravité inconnue du barème : {gravite!r}")
        return self.tarifs[type_degradation][gravite]

    def resume(self) -> dict:
        return {"version": self.version, "fictif": self.fictif, "source": self.source}


def bareme_depuis_dict(donnees: dict) -> Bareme:
    """Valide un barème : chaque type et chaque gravité doivent avoir un montant ≥ 0."""
    tarifs_bruts = donnees.get("tarifs")
    if not isinstance(tarifs_bruts, dict):
        raise ValueError("barème : clé 'tarifs' absente ou invalide")
    tarifs: dict = {}
    for t in TYPES:
        if t not in tarifs_bruts:
            raise ValueError(f"barème : type {t!r} manquant")
        tarifs[t] = {}
        for g in GRAVITES:
            if g not in tarifs_bruts[t]:
                raise ValueError(f"barème : gravité {g!r} manquante pour {t!r}")
            tarifs[t][g] = montant_decimal(tarifs_bruts[t][g], f"barème {t}/{g}")
    return Bareme(
        version=str(donnees.get("version", "inconnue")),
        fictif=bool(donnees.get("fictif", False)),
        source=str(donnees.get("source", "")),
        tarifs=tarifs,
    )


def charger_bareme(chemin: str | Path | None = None) -> Bareme:
    """Charge le barème JSON indiqué, ou le barème fictif par défaut."""
    chemin = Path(chemin) if chemin else CHEMIN_BAREME_FICTIF
    with open(chemin, encoding="utf-8") as f:
        return bareme_depuis_dict(json.load(f))
