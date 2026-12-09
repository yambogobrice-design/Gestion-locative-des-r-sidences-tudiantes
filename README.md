# ResiGest — Gestion locative des résidences étudiantes

Application web de gestion locative des résidences étudiantes de 2iE, développée pour la
Direction des Services Généraux (DSG). Projet Groupe 1 · Projet 4, cycle Ingénieur
Informatique et IA, S7A IIAA (2026-2027) — ECUE IIAA751 Projet logiciel.

## Fonctionnalités

| Profil | Fonctions principales |
|---|---|
| Étudiant | Dépôt et suivi de la demande de logement, quitus de début de semestre (US06), solde et reçus, annulation |
| Gestionnaire / Responsable DSG | Référentiel des chambres, instruction des demandes, attribution (capacités, dérogations), tableau de bord d'occupation et d'impayés, validation des retenues |
| Concierge | Remise des clés, états des lieux, dossier concierge (photos d'entrée), passeport intelligent de chambre (US13) |
| Comptable | Enregistrement des loyers et cautions, reçus PDF, validation des quitus, attestations « à jour » |

Module d'intelligence artificielle (US13) : **passeport intelligent de chambre** — vision par
ordinateur qui compare les photos d'entrée et de sortie (recalage ORB + homographie,
différences Lab), détecte et localise les dégradations (IoU ≥ 0,3), puis **propose** une
retenue sur caution. Le concierge corrige, la DSG valide : aucune décision automatique.

## Architecture

```
frontend/   Next.js 16 (React 19, Tailwind CSS 4 + daisyUI) — un espace par profil
backend/    FastAPI (Python 3.12+) — API REST /api/v1, SQLAlchemy 2, SQLite ou PostgreSQL
            (services métier, repositories, RBAC par rôle, journal d'audit)
ia/         passeport_chambre — module vision autonome (OpenCV), barème et retenue,
            évaluation sur jeu synthétique, sans dépendance au backend
docs/       Livrables du projet (L1 → L5)
Preparation/ Livrables de l'ECUE IIAA762 (certifications Oracle : IA et Data Science)
```

## Démarrage rapide (démonstration)

Prérequis : Python 3.12+, Node.js 20+.

```powershell
.\lancer_demo.ps1                 # prépare venv + base fictive, ouvre API et frontend
.\lancer_demo.ps1 -Reinitialiser  # repart du jeu de données initial
```

- Frontend : http://localhost:3000 (le frontend relaie `/api/v1` vers l'API)
- API : http://127.0.0.1:8000 · documentation Swagger : http://127.0.0.1:8000/docs

Comptes fictifs (mot de passe commun `Password123!`) : `gestion` (DSG), `compta`
(comptable), `concierge`, `etudiant1` à `etudiant8`.

Photos d'essai du passeport de chambre : `ia\resultats_demo\photos`.

### Démarrage manuel

```powershell
# API
cd backend
$env:DATABASE_URL = "sqlite:///./resigest_demo.db"
.\.venv\Scripts\python.exe -m scripts.seed_demo      # jeu de données fictif
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Frontend (autre terminal)
cd frontend
$env:RESIGEST_API_URL = "http://127.0.0.1:8000"
$env:PORT = "3000"
npm run dev
```

## Tests

```powershell
# Backend (76 tests) — depuis backend/, venv activé ou python du venv
.\.venv\Scripts\python.exe -m pytest -q

# Composant IA (41 tests) — depuis ia/
python -m pytest -q

# Frontend (25 tests Vitest + React Testing Library) — depuis frontend/
npm test

# Analyse statique et qualité
ruff check backend ia        # règles dans ruff.toml
cd frontend; npm run lint
```

La CI GitHub (`.github/workflows/ci.yml`) rejoue à chaque push : Ruff, tests backend avec
couverture (seuil 80 %), tests IA avec couverture (seuil 75 %), lint, tests et build du
frontend.

## Module IA (US13)

```powershell
cd ia
python -m pip install -r requirements.txt
python -m passeport_chambre demo                       # démonstration complète
python -m passeport_chambre evaluer --n 40 --graine 5000  # évaluation (localisation, fausses alertes)
python -m pytest -q                                    # tests du module
```

Résultats sur le jeu synthétique : localisation des dégradations à 93,3 % (seuil IoU 0,3),
0 fausse alerte, type exact sur les constats localisés.

## Équipe

YAMBOGO Brice · BAKO Stève Hakira Ange François · TIDJANI Mehdi Mastour Djide ·
OUEDRAOGO Rayengwende Abdel Yassine Rachide — Encadrant : Dr KONAN Marcelin.
