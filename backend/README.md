# ResiGest – Backend FastAPI

API REST du projet **ResiGest** (gestion locative des résidences étudiantes de 2iE),
implémentée selon le dossier de conception L2 : architecture en couches (ADR-01),
PostgreSQL + SQLAlchemy 2 + Alembic (ADR-03), sécurité JWT/bcrypt (ENF-01/02).

## Architecture

```
backend/
├── app/
│   ├── api/v1/          # Routes et schémas HTTP (contrat d'API L2 §4.1, 22 opérations)
│   │   └── deps.py      # RBAC : get_current_user (JWT) et require_roles
│   ├── services/        # Règles de gestion, transactions, PDF, scoring IA, audit
│   ├── repositories/    # Persistance et requêtes (un dépôt par entité)
│   ├── models/          # Modèles SQLAlchemy (14 tables du MLD L2 §5.2)
│   ├── schemas/         # DTO Pydantic (validation + sérialisation, montants en chaîne)
│   ├── core/            # Config (pydantic-settings), base SQLAlchemy, sécurité
│   ├── exceptions.py    # BusinessError au format {code, message, champs}
│   └── main.py          # App FastAPI, CORS, gestionnaires d'erreurs unifiés
├── migrations/          # Alembic (0001_initial crée le schéma depuis les modèles)
├── scripts/             # seed_demo.py : jeu de démonstration fictif (ENF-02)
├── tests/               # pytest : 50 tests (règles métier + 401/403 + PDF)
├── database/            # Schéma Prisma de référence (travail de Yassine, hors API)
└── requirements.txt     # Dépendances figées
```

Règles respectées : `api → services → repositories → models`, un seul format
d'erreur (y compris pour la validation FastAPI), RBAC sur chaque route,
montants en `NUMERIC(10,2)` (jamais de flottant), UUID applicatifs, horodatage UTC.

## Installation

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # puis ajuster les valeurs
```

## Démarrage

```powershell
# 1. Base de données : PostgreSQL recommandé (ADR-03), voir .env.example.
#    SQLite fonctionne aussi pour un démarrage local sans serveur :
#    DATABASE_URL=sqlite:///./resigest.db
# 2. Schéma + jeu de démonstration :
python -m scripts.seed_demo
# 3. API :
uvicorn app.main:app --reload
```

- Documentation interactive : http://localhost:8000/docs
- Contrat OpenAPI : http://localhost:8000/openapi.json

## Comptes de démonstration

| Profil | Identifiant | Mot de passe |
|---|---|---|
| Gestionnaire DSG | `gestion` | `Password123!` |
| Responsable DSG | `respo` | `Password123!` |
| Comptable | `compta` | `Password123!` |
| Concierge | `concierge` | `Password123!` |
| Étudiant | `etudiant1` / `etudiant2` / `etudiant3` | `Password123!` |

## Tests

```powershell
python -m pytest -q
```

Les tests utilisent SQLite en mémoire et couvrent : connexion et refus
401/403, doublons de chambre (409), demande active unique (409), attribution
transactionnelle (capacité, campus, échéances créées), paiements (référence
dupliquée 409, dépassement 422, reçu PDF), états des lieux, quitus (impayé,
sortie manquante), libération de la place au retour des clés, tableau de
bord et scores (503 sans modèle).

## Points d'arbitrage (à valider avec la DSG)

- `RESPONSABLE_DSG` (consultation des tableaux de bord, US05) est ajouté aux
  4 rôles du MLD L2 ; la « personne habilitée » autorise hors de l'outil (L1 §3.5).
- Les échéances semestrielles S1/S2 sont créées automatiquement à l'attribution,
  montant = `loyer_mensuel × LOYER_SEMESTRE` ; dates limites et périodes sont des
  paramètres de démonstration (`app/services/echeances.py`).
- La place est libérée au constat de sortie, saisi au retour des clés (L2 V5,
  SEQ-2) ; le quitus clôture ensuite l'attribution et la demande.
- L'accès « accès au logement non autorisé » (403) correspond au champ
  `etudiant.autorisation_acces_valide`.
- Le composant IA (US13) : le modèle joblib entraîné dans `ia/` est chargé via
  `MODEL_PATH` ; sans modèle, l'API répond 503 `MODELE_INDISPONIBLE`. Les
  variables et les seuils FAIBLE/MODERE/ELEVE sont dans
  `app/services/scoring_service.py`.
- Le quitus de *début* de semestre (US06, L1 v4) n'a pas de route dans le
  contrat L2 ; il reste à arbitrer.
- Le schéma Prisma de `backend/database/` (13 tables, sans `echeance_loyer`)
  reste une référence : le schéma canonique de l'API est SQLAlchemy (14 tables).
