"""Calcul de la retenue sur caution (US13), séparé de la vision.

Entrée : les constats (type, gravité, statut) et la caution versée.
Sortie : montant par constat, retenue proposée plafonnée à la caution et
restitution proposée. Le résultat reste une PROPOSITION : le concierge peut
corriger les constats, le gestionnaire DSG valide la retenue finale.

Règles :
- seul un constat au statut NOUVELLE est facturé ;
- chaque dégradation est comptée une seule fois (identifiant unique, statut DOUBLON exclu) ;
- retenue proposée = min(somme des montants, caution versée) ;
- restitution proposée = caution versée - retenue proposée.
"""
from __future__ import annotations

import copy
from decimal import Decimal

from .bareme import GRAVITES, TYPES, Bareme, charger_bareme, fcfa, montant_decimal

# Statuts d'un constat
NOUVELLE = "NOUVELLE"          # nouvelle dégradation, facturée
A_VERIFIER = "A_VERIFIER"      # incertain : non facturé tant que le concierge n'a pas tranché
PREEXISTANT = "PREEXISTANT"    # défaut consigné à l'entrée : non facturé
DOUBLON = "DOUBLON"            # même dégradation vue sur un autre cliché : non facturé
REJETE = "REJETE"              # écarté par le concierge
STATUTS_CONSTAT = (NOUVELLE, A_VERIFIER, PREEXISTANT, DOUBLON, REJETE)

# Statuts globaux de la proposition
PROPOSITION = "PROPOSITION"
VALIDEE = "VALIDEE"

ACTIONS = ("CONFIRMER", "REJETER", "MODIFIER", "AJOUTER", "VALIDER_ZONE")


class ErreurMetier(Exception):
    """Erreur métier au format d'erreur unique de l'API ResiGest."""

    def __init__(self, code: str, message: str, champs: dict | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.champs = champs or {}

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message, "champs": self.champs}


def calculer_proposition(constats: list[dict], zones: list[dict], caution_versee_fcfa, bareme: Bareme) -> dict:
    """Valorise les constats et calcule la retenue et la restitution proposées.

    Ne modifie pas ses arguments ; renvoie les champs financiers et le statut.
    """
    caution = montant_decimal(caution_versee_fcfa, "caution_versee_fcfa")
    constats = copy.deepcopy(constats)
    deja_comptes: set[str] = set()
    brute = Decimal("0")
    for c in constats:
        montant = bareme.montant(c["type"], c["gravite"])
        c["montant_fcfa"] = fcfa(montant)
        facture = c["statut"] == NOUVELLE and c["id"] not in deja_comptes
        c["pris_en_compte"] = facture
        if facture:
            deja_comptes.add(c["id"])
            brute += montant
    retenue = min(brute, caution)

    a_verifier: list[dict] = []
    for z in zones:
        if z["statut"] == A_VERIFIER and not z.get("verifiee_par_concierge"):
            a_verifier.append({
                "niveau": "ZONE", "zone": z["zone"], "paire": z["paire"], "constat_id": None,
                "raisons": list(z["raisons"]), "detail": "; ".join(z["details"]),
            })
    for c in constats:
        if c["statut"] == A_VERIFIER:
            a_verifier.append({
                "niveau": "CONSTAT", "zone": c["zone"], "paire": c["paire"], "constat_id": c["id"],
                "raisons": ["RESULTAT_INCERTAIN"], "detail": c.get("motif") or "",
            })

    return {
        "statut": A_VERIFIER if a_verifier else PROPOSITION,
        "constats": constats,
        "zones_a_verifier": a_verifier,
        "caution_versee_fcfa": fcfa(caution),
        "retenue_brute_fcfa": fcfa(brute),
        "plafonnement_applique": brute > caution,
        "retenue_proposee_fcfa": fcfa(retenue),
        "restitution_proposee_fcfa": fcfa(caution - retenue),
    }


def _recalculer(resultat: dict, bareme: Bareme) -> dict:
    calcul = calculer_proposition(resultat["constats"], resultat["zones"], resultat["caution_versee_fcfa"], bareme)
    resultat.update(calcul)
    return resultat


def _verifier_type_gravite(correction: dict) -> None:
    if "type" in correction and correction["type"] not in TYPES:
        raise ErreurMetier("TYPE_INVALIDE", "Type de dégradation inconnu.", {"type": correction["type"]})
    if "gravite" in correction and correction["gravite"] not in GRAVITES:
        raise ErreurMetier("GRAVITE_INVALIDE", "Gravité inconnue.", {"gravite": correction["gravite"]})


def appliquer_corrections(resultat: dict, corrections: list[dict], bareme: Bareme | None = None) -> dict:
    """Applique les corrections du concierge puis recalcule la proposition.

    Actions acceptées :
    - ``{"action": "CONFIRMER", "constat_id"}`` : le constat devient NOUVELLE ;
    - ``{"action": "REJETER", "constat_id", "commentaire"}`` : le constat devient REJETE ;
    - ``{"action": "MODIFIER", "constat_id", "type"?, "gravite"?, "statut"?, "doublon_de"?}`` ;
    - ``{"action": "AJOUTER", "zone", "type", "gravite", "commentaire"?}`` : dégradation non détectée ;
    - ``{"action": "VALIDER_ZONE", "zone", "paire", "commentaire"?}`` : zone contrôlée sur place.

    Renvoie une nouvelle proposition ; l'original n'est pas modifié.
    """
    bareme = bareme or charger_bareme()
    if resultat.get("statut") == VALIDEE:
        raise ErreurMetier("DEJA_VALIDEE", "La retenue a déjà été validée par le gestionnaire DSG.")
    res = copy.deepcopy(resultat)
    index = {c["id"]: c for c in res["constats"]}
    for correction in corrections:
        action = correction.get("action")
        if action not in ACTIONS:
            raise ErreurMetier("ACTION_INVALIDE", "Action de correction inconnue.", {"action": action})
        _verifier_type_gravite(correction)
        commentaire = correction.get("commentaire")

        if action in ("CONFIRMER", "REJETER", "MODIFIER"):
            constat = index.get(correction.get("constat_id"))
            if constat is None:
                raise ErreurMetier("CONSTAT_INTROUVABLE", "Constat introuvable.",
                                   {"constat_id": correction.get("constat_id")})
            if action == "CONFIRMER":
                constat["statut"] = NOUVELLE
            elif action == "REJETER":
                constat["statut"] = REJETE
            else:
                for cle in ("type", "gravite"):
                    if cle in correction:
                        constat[cle] = correction[cle]
                if "statut" in correction:
                    if correction["statut"] not in STATUTS_CONSTAT or correction["statut"] == A_VERIFIER:
                        raise ErreurMetier("STATUT_INVALIDE", "Statut de constat non autorisé.",
                                           {"statut": correction["statut"]})
                    constat["statut"] = correction["statut"]
                elif constat["statut"] == A_VERIFIER:
                    constat["statut"] = NOUVELLE  # corriger un constat incertain revient à le confirmer
                if "doublon_de" in correction:
                    if correction["doublon_de"] not in index or correction["doublon_de"] == constat["id"]:
                        raise ErreurMetier("CONSTAT_INTROUVABLE", "Constat de référence du doublon introuvable.",
                                           {"doublon_de": correction["doublon_de"]})
                    constat["doublon_de"] = correction["doublon_de"]
                    constat["statut"] = DOUBLON
            constat["corrige_par_concierge"] = True
            if commentaire:
                constat["commentaire_concierge"] = commentaire

        elif action == "AJOUTER":
            zone = correction.get("zone")
            if not zone or "type" not in correction or "gravite" not in correction:
                raise ErreurMetier("CHAMPS_REQUIS", "Zone, type et gravité sont requis pour ajouter un constat.",
                                   {"zone": zone})
            n = 1 + sum(1 for c in res["constats"] if c["zone"] == zone and c["source"] == "CONCIERGE")
            nouveau = {
                "id": f"{zone}-M{n:02d}", "zone": zone, "paire": None, "source": "CONCIERGE",
                "statut": NOUVELLE, "type": correction["type"], "gravite": correction["gravite"],
                "confiance": None, "bbox_entree": None, "bbox_sortie": None, "surface_relative": None,
                "motif": "ajouté par le concierge", "doublon_de": None, "corrige_par_concierge": True,
                "mesures": None, "montant_fcfa": "0.00", "pris_en_compte": False,
            }
            if commentaire:
                nouveau["commentaire_concierge"] = commentaire
            res["constats"].append(nouveau)
            index[nouveau["id"]] = nouveau

        else:  # VALIDER_ZONE
            cible = [z for z in res["zones"] if z["zone"] == correction.get("zone")
                     and z["paire"] == correction.get("paire")]
            if not cible:
                raise ErreurMetier("ZONE_INTROUVABLE", "Zone ou paire de photos introuvable.",
                                   {"zone": correction.get("zone"), "paire": correction.get("paire")})
            cible[0]["verifiee_par_concierge"] = True
            if commentaire:
                cible[0]["commentaire_concierge"] = commentaire

        res.setdefault("historique_corrections", []).append(copy.deepcopy(correction))
    return _recalculer(res, bareme)


def valider_retenue(resultat: dict, retenue_finale_fcfa=None, motif: str | None = None) -> dict:
    """Validation de la retenue finale par le gestionnaire DSG.

    Le contrôle du rôle (GESTIONNAIRE_DSG) relève de la route API. Ici :
    - refus tant qu'il reste des zones ou constats A_VERIFIER ;
    - retenue finale par défaut = retenue proposée ; sinon motif obligatoire ;
    - retenue finale bornée par la caution versée (0 ≤ retenue ≤ caution).
    """
    if resultat.get("statut") == VALIDEE:
        raise ErreurMetier("DEJA_VALIDEE", "La retenue a déjà été validée.")
    if resultat.get("statut") == A_VERIFIER or resultat.get("zones_a_verifier"):
        raise ErreurMetier("CONSTATS_A_VERIFIER",
                           "Des zones ou constats restent à vérifier par le concierge avant validation.",
                           {"zones_a_verifier": len(resultat.get("zones_a_verifier", []))})
    caution = montant_decimal(resultat["caution_versee_fcfa"], "caution_versee_fcfa")
    proposee = montant_decimal(resultat["retenue_proposee_fcfa"], "retenue_proposee_fcfa")
    if retenue_finale_fcfa is None:
        finale = proposee
    else:
        try:
            finale = montant_decimal(retenue_finale_fcfa, "retenue_finale_fcfa")
        except ValueError as exc:
            raise ErreurMetier("RETENUE_INVALIDE", str(exc), {"retenue_finale_fcfa": str(retenue_finale_fcfa)}) from exc
    if finale > caution:
        raise ErreurMetier("RETENUE_SUPERIEURE_A_LA_CAUTION", "La retenue ne peut pas dépasser la caution versée.",
                           {"retenue_finale_fcfa": fcfa(finale), "caution_versee_fcfa": fcfa(caution)})
    if finale != proposee and not (motif and motif.strip()):
        raise ErreurMetier("MOTIF_REQUIS", "Un motif est requis lorsque la retenue validée diffère de la proposition.",
                           {"retenue_proposee_fcfa": fcfa(proposee), "retenue_finale_fcfa": fcfa(finale)})
    res = copy.deepcopy(resultat)
    res["statut"] = VALIDEE
    res["validation_requise"] = False
    res["validation"] = {
        "retenue_validee_fcfa": fcfa(finale),
        "restitution_validee_fcfa": fcfa(caution - finale),
        "ecart_avec_proposition_fcfa": fcfa(abs(finale - proposee)),
        "motif": motif.strip() if motif else None,
    }
    return res
