"""ResiGest US13 : Passeport intelligent de chambre.

Compare les photos d'entrée et de sortie d'une chambre, relève les nouvelles
dégradations et propose une retenue sur la caution. La proposition est
corrigeable par le concierge et validée par le gestionnaire DSG.
"""
from .analyse import PairePhotos, analyser_etat_des_lieux
from .bareme import Bareme, charger_bareme
from .retenue import ErreurMetier, appliquer_corrections, calculer_proposition, valider_retenue
from .vision import VERSION_MODELE, ParametresVision

__all__ = [
    "PairePhotos",
    "analyser_etat_des_lieux",
    "Bareme",
    "charger_bareme",
    "ErreurMetier",
    "appliquer_corrections",
    "calculer_proposition",
    "valider_retenue",
    "ParametresVision",
    "VERSION_MODELE",
]
