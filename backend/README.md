# ResiGest – Backend (squelette)

Architecture en couches (à remplir dans cet ordre : `models` → `schemas` →
`repositories` → `services` → `api/v1`).

```
backend/
├── app/
│   ├── main.py            # Point d'entrée : app FastAPI, middlewares, erreurs, routers
│   ├── core/              # Config (pydantic-settings), base SQLAlchemy, sécurité (JWT, bcrypt)
│   ├── models/            # Tables SQLAlchemy (MLD L2 §5.2)
│   ├── schemas/           # DTO Pydantic : validation des entrées + forme des sorties
│   ├── repositories/      # Accès BDD : requêtes SQL isolées (un par entité)
│   ├── services/          # Règles de gestion, transactions (couche métier)
│   └── api/v1/            # Routes REST, RBAC, codes HTTP (contrat L2 §4.1)
├── migrations/            # Alembic : versionnage du schéma BDD
├── tests/                 # pytest : unitaires (services) + intégration (TestClient)
└── requirements.txt       # Dépendances figées
```

Règles à respecter :

1. Dépendances à sens unique : `api → services → repositories → models`.
   Le métier ne connaît pas HTTP, les repositories ne contiennent pas de règles.
2. Pydantic valide la *forme* (types, formats) ; les services valident le
   *métier* (doublons, capacité, transitions) et lèvent des erreurs métier.
3. Un seul format d'erreur : `{"code", "message", "champs"}` (401/403/404/409/422).
4. Auth/RBAC : JWT décodé via `Depends`, rôle vérifié route par route (ENF-01/02).
5. Montants en `NUMERIC(10,2)` (jamais de flottant), UUID applicatifs, horodatage UTC.
