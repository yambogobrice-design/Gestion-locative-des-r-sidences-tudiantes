# Base de données ResiGest (PostgreSQL + Prisma)

Ce dossier est autonome : il contient le schéma Prisma, les migrations SQL versionnées, le script de seed minimal et les scripts de vérification pour le projet **ResiGest** (gestion locative des résidences étudiantes — 2iE, Groupe 1).

---

## 1. Prérequis

- **Node.js** : v20+ minimum (v24 LTS recommandée) et **npm**
- **PostgreSQL** : v14+ (v18 recommandée), serveur local démarré sur `localhost:5432`
- **Git**

Vérifier vos versions :

```bash
node -v
npm -v
psql --version
```

---

## 2. Cloner le dépôt

```bash
git clone <URL_DU_DEPOT>
cd Gestion-locative-des-r-sidences-tudiantes/database
```

---

## 3. Créer la base PostgreSQL locale

Adaptez le nom d'utilisateur (`postgres` par défaut) et saisissez votre mot de passe PostgreSQL local (`VOTRE_MOT_DE_PASSE`).

### Windows (PowerShell)

```powershell
$env:PGPASSWORD='VOTRE_MOT_DE_PASSE'
psql -h localhost -U postgres -c "CREATE DATABASE resigest ENCODING 'UTF8';"
psql -h localhost -U postgres -c "ALTER DATABASE resigest SET timezone TO 'UTC';"
```

> Si `psql` n'est pas dans le `PATH`, utilisez le chemin complet, par exemple :
> `& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h localhost -U postgres ...`

### Linux / macOS (bash / zsh)

```bash
PGPASSWORD='VOTRE_MOT_DE_PASSE' psql -h localhost -U postgres -c "CREATE DATABASE resigest ENCODING 'UTF8';"
PGPASSWORD='VOTRE_MOT_DE_PASSE' psql -h localhost -U postgres -c "ALTER DATABASE resigest SET timezone TO 'UTC';"
```

---

## 4. Configurer `.env`

Copiez `.env.example` vers `.env` puis remplacez `VOTRE_MOT_DE_PASSE` par votre mot de passe PostgreSQL local :

### Windows (PowerShell)

```powershell
Copy-Item .env.example .env
```

### Linux / macOS

```bash
cp .env.example .env
```

Contenu attendu de `database/.env` :

```env
DATABASE_URL="postgresql://postgres:VOTRE_MOT_DE_PASSE@localhost:5432/resigest?schema=public"
```

---

## 5. Installer les dépendances, migrer et générer le client Prisma

Toujours depuis `database/` :

```bash
npm install
npx prisma migrate deploy
npx prisma generate
```

---

## 6. Exécuter le seed minimal

Le seed est idempotent et insère uniquement le campus pilote **Ouagadougou** :

```bash
npm run db:seed
```

---

## 7. Vérifier que tout fonctionne

```bash
npm run db:check
npx prisma validate
npx prisma migrate status
```

Vous pouvez aussi vérifier les tables dans `psql` :

```bash
psql -h localhost -U postgres -d resigest -c "\dt" -c "\d chambre" -c "\d demande_logement"
```

Et explorer les données visuellement avec Prisma Studio :

```bash
npm run db:studio
```

---

## 8. Workflow pour modifier le schéma (en équipe)

1. Modifiez `database/prisma/schema.prisma`.
2. Générez une nouvelle migration sans l'appliquer si vous devez ajouter du SQL brut (`CHECK`, index partiel, trigger) :
   ```bash
   npx prisma migrate dev --create-only --name nom_de_la_migration
   ```
   Sinon, créez et appliquez directement :
   ```bash
   npx prisma migrate dev --name nom_de_la_migration
   ```
3. Régénérez le client Prisma :
   ```bash
   npx prisma generate
   ```
4. Commitez `prisma/schema.prisma` et le nouveau dossier dans `prisma/migrations/`.
5. Quand un collègue fait `git pull`, il exécute simplement dans `database/` :
   ```bash
   npm install
   npx prisma migrate deploy
   npx prisma generate
   ```

> **Règle absolue** : ne jamais modifier la base à la main sans migration versionnée.

---

## 9. Commandes utiles

| Commande | Rôle |
|---|---|
| `npm run db:generate` | Génère le client Prisma dans `generated/prisma/` |
| `npm run db:migrate` | Crée et applique une migration en développement (`prisma migrate dev`) |
| `npm run db:deploy` | Applique les migrations existantes (`prisma migrate deploy`) |
| `npm run db:seed` | Exécute le seed minimal idempotent |
| `npm run db:check` | Vérifie les 13 tables, les contraintes CHECK, l'index partiel et le trigger |
| `npm run db:studio` | Ouvre Prisma Studio dans le navigateur |
| `npm run db:reset` | Réinitialise la base locale (attention : supprime les données locales) |

---

## 10. Dépannage

- **Mot de passe refusé (`password authentication failed`)** : vérifiez `DATABASE_URL` dans `database/.env` et le mot de passe du compte `postgres`.
- **Base déjà existante (`database "resigest" already exists`)** : passez directement à l'étape 4 (`Copy-Item .env.example .env`) sans recréer la base.
- **Port `5432` occupé ou connexion refusée** : vérifiez que le service PostgreSQL est démarré (`services.msc` sous Windows, `systemctl status postgresql` sous Linux, `brew services list` sous macOS) et ajustez le port dans `.env` si besoin.
- **`psql` introuvable** : ajoutez le dossier `bin/` de PostgreSQL à votre `PATH` (ex. `C:\Program Files\PostgreSQL\18\bin` sous Windows) ou appelez l'exécutable par son chemin complet.
- **Migration en conflit / échec** : vérifiez `npx prisma migrate status`. En local uniquement, si la base ne contient pas de données importantes, vous pouvez utiliser `npm run db:reset` puis `npm run db:seed`.

---

## 11. Règles d'équipe (Sécurité)

- **Ne JAMAIS commiter `.env`** (il est ignoré par `.gitignore`).
- Aucun mot de passe réel ne doit apparaître dans le code, les scripts, le README ou l'historique Git.
- Vérifiez avant tout commit :
  ```bash
  git status
  git check-ignore -v database/.env
  ```
