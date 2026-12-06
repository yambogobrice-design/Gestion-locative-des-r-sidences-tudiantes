# ResiGest – US13 : Passeport intelligent de chambre (vision par ordinateur)

Module Python autonome qui compare les photos d'entrée et de sortie d'une chambre,
relève les nouvelles dégradations et propose une retenue sur la caution (50 000 FCFA
par défaut).

Le module fournit une **proposition**. Le concierge peut corriger les constats et le
gestionnaire DSG valide la retenue finale. Aucune retenue n'est appliquée automatiquement.

> **Décision de l'équipe (05/12/2026)** : pour US13, l'analyse se fait par ordinateur
> sur les photos d'entrée et de sortie. Cette approche remplace la classification
> textuelle des observations (TF-IDF + classifieur linéaire) décrite dans les
> livrables L1 et L3.

## Contenu

```
ia/
├── passeport_chambre/
│   ├── vision.py            # qualité, recalage ORB + homographie, différences Lab, régions
│   ├── analyse.py           # orchestration : paires -> constats -> proposition JSON
│   ├── retenue.py           # calcul financier, corrections du concierge, validation DSG
│   ├── bareme.py            # chargement et contrôle du barème
│   ├── bareme_fictif.json   # barème FICTIF (en attendant celui de la DSG)
│   ├── synthetique.py       # photos fictives + vérité terrain (démo, tests, évaluation)
│   ├── evaluation.py        # mesure sur le jeu fictif
│   └── __main__.py          # commandes demo / analyser / evaluer
├── exemples/
│   ├── reponse_analyse_exemple.json   # sortie réelle de la démonstration
│   ├── route_fastapi_exemple.py       # raccordement FastAPI à adapter dans le backend
│   ├── serveur_test.py                # API d'exemple + page de test (profil simulé)
│   └── page_test/                     # page de test concierge / DSG (design system ResiGest)
├── tests/                   # pytest : scénarios US13 et calcul financier
├── requirements.txt
└── pytest.ini
```

Le module ne dépend ni du backend, ni du frontend, ni de la base de données.

## Installation et commandes

Depuis le dossier `ia/` (Python 3.10 ou plus récent ; testé sous 3.13) :

```powershell
python -m pip install -r requirements.txt
```

| Commande | Rôle |
|---|---|
| `python -m passeport_chambre demo` | Génère des photos fictives d'une chambre, lance l'analyse, applique des corrections du concierge et la validation DSG. Résultats dans `resultats_demo/` : photos, `manifeste.json`, `1_analyse.json`, `2_apres_corrections_concierge.json`, `3_validation_dsg.json` et `annotations/` (photos de sortie encadrées). |
| `python -m passeport_chambre analyser --manifeste resultats_demo/manifeste.json --annotations annot` | Analyse des photos locales décrites par un manifeste. |
| `python -m passeport_chambre analyser --zone mur_lit --entree e.jpg --sortie s.jpg` | Analyse une seule paire. |
| `python -m passeport_chambre evaluer --n 40` | Mesure sur un jeu fictif généré avec vérité terrain. |
| `python -m pytest -q` | Tests. |
| `python -m uvicorn exemples.serveur_test:app --port 8013` | Page de test sur http://127.0.0.1:8013/ (voir ci-dessous). Nécessite `fastapi`, `uvicorn` et `python-multipart` (déjà dans `backend/requirements.txt`, sauf `python-multipart`). |

### Page de test

`exemples/serveur_test.py` sert une page qui reprend le design system du frontend ResiGest
(jetons de couleur, police Inter, cartes, badges, logo 2iE). Le profil connecté est simulé.
Pour passer de **Concierge** à **Gestionnaire DSG**, cliquez sur le badge du profil dans
l'en-tête, ou ouvrez directement http://127.0.0.1:8013/?profil=dsg. L'authentification
réelle n'est pas branchée : cette page sert uniquement aux essais et ne doit pas être
déployée.

1. Profil Concierge :
   - cliquez sur **Photos de démo**, ou ajoutez vos propres photos zone par zone ;
   - cliquez sur **Analyser les photos** ;
   - les constats sont encadrés sur les photos (vue Entrée ou Sortie) ;
   - pour chaque constat : Confirmer, Modifier (type, gravité) ou Rejeter. Vous pouvez
     aussi marquer une zone comme contrôlée ou ajouter une dégradation non détectée.
2. Profil Gestionnaire DSG (badge du profil dans l'en-tête) :
   - consultez le récapitulatif et les corrections du concierge ;
   - validez la retenue proposée, ou saisissez un autre montant avec un motif.
3. Après la validation, **Recommencer un essai** efface la proposition en mémoire.

Format du manifeste (les chemins sont relatifs au manifeste) :

```json
{
  "caution_versee_fcfa": "50000.00",
  "paires": [
    {"zone": "mur_lit", "entree": "photos/mur_lit_entree.jpg", "sortie": "photos/mur_lit_sortie.jpg",
     "defauts_preexistants": [
       {"description": "éclat noté à l'entrée", "bbox": {"x": 0.42, "y": 0.30, "largeur": 0.06, "hauteur": 0.05}}
     ]}
  ]
}
```

## Fonctionnement

### Vision (`vision.py`)

Pour chaque paire de photos d'une même zone :

1. **Contrôle des photos** : photo absente (`PHOTO_MANQUANTE`), illisible (`PHOTO_ILLISIBLE`),
   floue (`PHOTO_FLOUE`, variance du laplacien) ou mal exposée (`EXPOSITION_INADAPTEE`).
2. **Recalage** de la photo de sortie sur la photo d'entrée : points ORB, appariement,
   homographie RANSAC. Si le recalage échoue (autre pièce, cadrage trop différent) :
   `CLICHES_NON_COMPARABLES`.
3. **Normalisation de l'éclairage** en deux passes : gain et décalage de luminance, teinte
   moyenne. La seconde passe exclut les zones modifiées.
4. **Carte des différences** en luminance et en couleur (espace Lab). Elle tolère un
   décalage résiduel de 2 px. Si plus de 20 % de l'image change : `CHANGEMENT_TROP_ETENDU`.
5. **Régions** : les fragments voisins sont fusionnés, donc une dégradation donne un seul
   constat. Pour chaque région, le module calcule :
   - la boîte normalisée sur la photo d'entrée et sur la photo de sortie ;
   - un type indicatif : `tache`, `rayure_fissure`, `trou_casse` ou `autre` ;
   - une gravité (`LEGERE`, `MOYENNE` ou `IMPORTANTE`), selon la surface ou la longueur ;
   - un indice de confiance.

Un défaut déjà visible sur la photo d'entrée ne crée pas de différence. Il n'est donc
pas relevé.

### Qualification des constats (`analyse.py`)

| Statut | Signification | Facturé |
|---|---|---|
| `NOUVELLE` | Différence nette absente de la photo d'entrée | oui |
| `A_VERIFIER` | Confiance < 0,55, zone en bord de cadrage, aggravation possible d'un défaut consigné, ou doublon impossible à vérifier | non, tant que le concierge n'a pas tranché |
| `PREEXISTANT` | Constat contenu dans un défaut consigné sur la fiche d'entrée (US09), de taille comparable | non |
| `DOUBLON` | Même dégradation vue sur un autre cliché de la même zone. Les clichés sont recalés entre eux pour le vérifier. | non |
| `REJETE` | Écarté par le concierge | non |

Statut global : `A_VERIFIER` s'il reste une zone ou un constat à vérifier, sinon
`PROPOSITION`. Après validation par la DSG, il devient `VALIDEE`.

### Calcul financier (`retenue.py`, séparé de la vision)

- montant par constat = barème[type][gravité] ;
- seul un constat `NOUVELLE` est facturé, une seule fois (identifiant unique) ;
- `retenue_proposee_fcfa = min(somme, caution versée)` ; `plafonnement_applique` l'indique ;
- `restitution_proposee_fcfa = caution versée - retenue proposée` ;
- les montants sont des chaînes décimales à 2 chiffres, comme dans le contrat API L2, et
  aucun flottant n'est accepté.

Le barème `bareme_fictif.json` est **fictif** (`"fictif": true`, recopié dans chaque
réponse avec un avertissement). Pour le barème de la DSG, créez un fichier au même format
et passez-le avec `charger_bareme(chemin)` ou `--bareme`.

### Corrections du concierge et validation DSG

```python
from passeport_chambre import analyser_etat_des_lieux, appliquer_corrections, valider_retenue

resultat = analyser_etat_des_lieux(paires, caution_versee_fcfa="50000.00")
resultat = appliquer_corrections(resultat, [
    {"action": "REJETER", "constat_id": "mur_lit-02", "commentaire": "ombre portée"},
    {"action": "MODIFIER", "constat_id": "porte-01", "gravite": "MOYENNE"},
    {"action": "CONFIRMER", "constat_id": "bureau-01"},
    {"action": "AJOUTER", "zone": "salle_de_bain", "type": "autre", "gravite": "MOYENNE",
     "commentaire": "robinet cassé"},
    {"action": "VALIDER_ZONE", "zone": "fenetre", "paire": 5, "commentaire": "contrôlée sur place"},
])
valide = valider_retenue(resultat)                                  # retenue proposée
valide = valider_retenue(resultat, "10000", motif="réparé en partie")  # montant ajusté : motif obligatoire
```

La validation est refusée si :

- des zones ou des constats sont encore à vérifier (`CONSTATS_A_VERIFIER`) ;
- la retenue dépasse la caution (`RETENUE_SUPERIEURE_A_LA_CAUTION`) ;
- le montant change sans motif (`MOTIF_REQUIS`) ;
- la retenue est déjà validée (`DEJA_VALIDEE`).

Les erreurs sont des `ErreurMetier` au format `{"code", "message", "champs"}`. Le contrôle
du rôle (concierge, gestionnaire DSG) relève de la route API.

## Réponse JSON

Exemple complet : [`exemples/reponse_analyse_exemple.json`](exemples/reponse_analyse_exemple.json). Il contient 2 nouvelles
dégradations, un défaut déjà présent sur les deux photos (non relevé), une rayure vue sous
deux angles (`DOUBLON`), un défaut consigné à l'entrée (`PREEXISTANT`) et une photo de
sortie manquante (`A_VERIFIER`). Extrait :

```json
{
  "schema_version": "1.0",
  "user_story": "US13",
  "version_modele": "cv-diff-0.1",
  "statut": "A_VERIFIER",
  "validation_requise": true,
  "caution_versee_fcfa": "50000.00",
  "bareme": {"version": "fictif-2026-12", "fictif": true, "source": "Barème FICTIF ..."},
  "constats": [
    {"id": "mur_lit-01", "zone": "mur_lit", "paire": 0, "source": "VISION", "statut": "NOUVELLE",
     "type": "trou_casse", "gravite": "LEGERE", "confiance": 1.0,
     "bbox_entree": {"x": 0.6388, "y": 0.3533, "largeur": 0.04, "hauteur": 0.06},
     "bbox_sortie": {"x": 0.6693, "y": 0.3492, "largeur": 0.0433, "hauteur": 0.0652},
     "surface_relative": 0.00176, "motif": "différence nette absente de la photo d'entrée",
     "doublon_de": null, "corrige_par_concierge": false, "mesures": {"...": "..."},
     "montant_fcfa": "5000.00", "pris_en_compte": true}
  ],
  "zones": [{"zone": "mur_lit", "paire": 0, "statut": "ANALYSEE", "raisons": [], "qualite": {"...": "..."}}],
  "zones_a_verifier": [
    {"niveau": "ZONE", "zone": "fenetre", "paire": 5, "constat_id": null,
     "raisons": ["PHOTO_MANQUANTE"], "detail": "photo de sortie : absente"}
  ],
  "retenue_brute_fcfa": "25000.00",
  "plafonnement_applique": false,
  "retenue_proposee_fcfa": "25000.00",
  "restitution_proposee_fcfa": "25000.00",
  "avertissements": ["Proposition automatique : ...", "Barème FICTIF : ...", "..."],
  "historique_corrections": [],
  "validation": null
}
```

Après `valider_retenue` : `"statut": "VALIDEE"`, `"validation_requise": false` et
`"validation": {"retenue_validee_fcfa", "restitution_validee_fcfa", "ecart_avec_proposition_fcfa", "motif"}`.

## Mesures et limites

**Aucune photo réelle annotée n'est disponible.** La mesure suivante porte uniquement sur
le jeu **fictif** produit par `synthetique.py` : un pan de mur généré, photographié deux
fois avec un cadrage, un éclairage et un bruit différents. Elle vérifie que la chaîne
fonctionne et le critère L1 (zone modifiée surlignée dans au moins 8 cas sur 10). Elle ne
mesure pas la performance sur de vraies chambres.

Mesure avec un seuil IoU de 0,3, sur 40 paires par jeu :

| Indicateur | Jeu de mise au point (`--graine 1000`) | Jeu non utilisé pour la mise au point (`--graine 5000`) |
|---|---|---|
| Paires avec une dégradation nouvelle | 30 | 30 |
| Taux de localisation | 100 % (30/30) | 93,3 % (28/30) |
| Type indicatif correct, parmi les dégradations localisées | 100 % | 96,4 % (27/28) |
| Paires sans dégradation nouvelle, dont 5 avec un défaut déjà présent | 10 | 10 |
| Fausses alertes | 0 % | 0 % |

Le générateur et les seuils ont été mis au point ensemble : même le second jeu reste
plus favorable que des photos réelles.
Le temps de calcul est d'environ 0,7 s par paire sur CPU (photos ramenées à 800 px de large).

Limites connues :

- **Cadrage** : les deux photos doivent montrer la même zone sous un angle proche. Prévoir
  dans l'écran concierge un guide de cadrage (photo d'entrée en transparence). Un mur
  peu texturé (sans repères) peut empêcher le recalage, ce qui donne `A_VERIFIER`.
- **Changements non liés à une dégradation** : objets déplacés, ombres ou reflets peuvent
  produire des constats. Le concierge les rejette.
- Le **type et la gravité** sont donnés par des règles simples, sans modèle entraîné. Par
  exemple, un trou sur une affiche colorée peut être classé « tache ». La gravité dépend du
  cadrage (surface relative).
- Les seuils de `ParametresVision` sont à recalibrer sur des paires réelles. Prochaine
  étape : constituer un jeu de photos annotées d'au moins 30 paires et mesurer à nouveau.
- Le barème est fictif tant que la DSG n'a pas fourni le sien.

## Raccordement au backend (pour Brice)

État du dépôt au 05/12/2026 : depuis la PR #4, `main` contient l'API FastAPI du contrat L2.
Elle comprend l'authentification JWT, la dépendance `require_roles` (`app/api/deps.py`) et
les routes `POST` et `GET /attributions/{attribution_id}/etats-des-lieux` (US09). Aucune
route ne traite encore les photos du Passeport de chambre. Côté backend, US13 correspond
pour l'instant au score de risque de retard (`/scores-risque`). Le module n'est pas encore
branché : aucun fichier du backend n'a été modifié.

Étapes :

1. **Dépendances** : ajouter `opencv-python-headless==4.12.0.88`, `numpy==2.2.6` et `python-multipart` (envoi des photos) à
   `backend/requirements.txt`. Rendre `ia/` importable, par exemple en lançant uvicorn depuis
   `backend/` avec `PYTHONPATH=../ia`, ou en copiant `ia/` dans l'image Docker.
2. **Routes** : reprendre [`exemples/route_fastapi_exemple.py`](exemples/route_fastapi_exemple.py) dans `backend/app/api/v1/`
   (préfixe `/api/v1`, routes relatives à `/attributions/{attribution_id}/passeport`) :

   | Route | Profil | Appel du module |
   |---|---|---|
   | `POST /analyse` (multipart : `zones[]`, `photos_entree[]`, `photos_sortie[]`, `defauts_preexistants` facultatif) | Concierge | `analyser_etat_des_lieux` |
   | `GET /analyse` | Concierge, DSG | lecture de la proposition enregistrée |
   | `PATCH /analyse` (`{"corrections": [...]}`) | Concierge | `appliquer_corrections` |
   | `POST /validation` (`{"retenue_finale_fcfa", "motif"}`) | Gestionnaire DSG | `valider_retenue` |

   Remplacer `exiger_role` par `require_roles(Role.CONCIERGE)` ou `require_roles(Role.GESTIONNAIRE_DSG)`
   (`app/api/deps.py`), avec le filtre campus du
   concierge. Appeler l'analyse avec `run_in_threadpool`, car le calcul est long et sur CPU.
   Traduire `ErreurMetier` en réponse 404, 409 ou 422 au format d'erreur unique.
3. **Services** :
   - `caution_versee(attribution_id)` : somme des paiements `CAUTION` de l'attribution ;
   - photos d'entrée : à enregistrer lors de l'état des lieux d'entrée (US09/US13) dans
     `DOCUMENTS_DIR`, puis à relire pour l'analyse de sortie, ce qui évite de les renvoyer ;
   - défauts consignés à l'entrée : à passer dans `PairePhotos.defauts_preexistants` ;
   - `MODEL_VERSION` (`.env.example`) peut reprendre `passeport_chambre.VERSION_MODELE`.
4. **Persistance** :
   - la retenue **validée** va dans `etat_des_lieux.retenue_caution` (type `SORTIE`). Le
     quitus (`POST /quitus`) en déduit `montant_retenu` et `montant_restitue` ;
   - le JSON de la proposition (constats, corrections, validation) n'a pas encore de place
     dans le schéma Prisma. Il faut une table `analyse_passeport` ou une colonne JSONB, à
     ajouter par migration avec le responsable de la base ;
   - à défaut, enregistrer le fichier JSON dans `DOCUMENTS_DIR`.
5. **Audit (ENF-06)** : écrire dans `journal_audit` : `CREATION` (analyse), `MODIFICATION`
   (chaque correction, avec `historique_corrections`) et `VALIDATION` (décision DSG).
6. **Tests d'intégration** : pour chaque route, vérifier :
   - qu'un profil non autorisé reçoit 403 ;
   - que la validation est refusée avec 409 `CONSTATS_A_VERIFIER` tant que la zone n'est
     pas vérifiée ;
   - qu'une retenue supérieure à la caution reçoit 422.

## Affichage des résultats (frontend)

- **Écran concierge** : afficher chaque photo de sortie et superposer un cadre par constat
  à partir de `bbox_sortie`. Les coordonnées sont normalisées : `left = x × 100 %`,
  `top = y × 100 %`, `width = largeur × 100 %`, `height = hauteur × 100 %` dans un conteneur
  `position: relative`. Couleur selon `statut` : rouge pour `NOUVELLE`, orange pour
  `A_VERIFIER`, bleu pour `PREEXISTANT`, gris pour `DOUBLON` et `REJETE`. Pour chaque constat :
  - afficher type, gravité, montant et motif ;
  - proposer les boutons Confirmer, Rejeter et Modifier (type, gravité), qui envoient
    `PATCH /analyse`.

  Lister `zones_a_verifier` avec la raison (photo manquante, floue, non comparable),
  l'action « Zone contrôlée » et l'action « Ajouter une dégradation ».
- **Écran gestionnaire DSG** :
  - afficher le récapitulatif : caution, constats facturés, `retenue_proposee_fcfa`,
    `restitution_proposee_fcfa` et `plafonnement_applique` ;
  - afficher les avertissements, en particulier « barème fictif » ;
  - prévoir un champ de montant final avec motif, puis le bouton « Valider la retenue »,
    désactivé tant que `statut` vaut `A_VERIFIER`.
