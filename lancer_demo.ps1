<#
.SYNOPSIS
  Lance la démonstration ResiGest : API FastAPI et frontend Next.js, sur des données fictives.

.DESCRIPTION
  1. Prépare l'environnement Python du backend (backend\.venv) s'il n'existe pas.
  2. Crée la base SQLite de démonstration backend\resigest_demo.db et son jeu de données
     (scripts\seed_demo.py : comptes, chambres, demandes, quitus, paiements).
  3. Ouvre deux fenêtres PowerShell : l'API (uvicorn) puis le frontend (npm run dev).
     Le frontend relaie /api/v1 vers l'API : une seule adresse à ouvrir dans le navigateur.
  Fermez les deux fenêtres pour tout arrêter.

.PARAMETER Reinitialiser
  Supprime la base de démonstration pour repartir du jeu de données initial.

.PARAMETER Python
  Interpréteur Python à utiliser à la place de backend\.venv (ex. un environnement existant).

.PARAMETER PreparerSeulement
  Prépare l'environnement et la base sans démarrer les serveurs.

.EXAMPLE
  .\lancer_demo.ps1
  .\lancer_demo.ps1 -Reinitialiser
#>
param(
  [switch]$Reinitialiser,
  [string]$Python = "",
  [int]$PortApi = 8000,
  [int]$PortFront = 3000,
  [switch]$PreparerSeulement
)

$ErrorActionPreference = "Stop"
$racine = $PSScriptRoot
$backend = Join-Path $racine "backend"
$frontend = Join-Path $racine "frontend"
$base = Join-Path $backend "resigest_demo.db"
$urlBase = "sqlite:///./resigest_demo.db"

function Etape([string]$texte) { Write-Host "`n==> $texte" -ForegroundColor Cyan }

# --- 1. Environnement Python -------------------------------------------------------------
if (-not $Python) {
  $Python = Join-Path $backend ".venv\Scripts\python.exe"
  if (-not (Test-Path $Python)) {
    Etape "Création de l'environnement Python (backend\.venv)"
    $lanceur = if (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
    & $lanceur -m venv (Join-Path $backend ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Impossible de créer l'environnement Python : installez Python 3.12." }
    & $Python -m pip install --disable-pip-version-check -q -r (Join-Path $backend "requirements.txt")
    if ($LASTEXITCODE -ne 0) { throw "Installation des dépendances du backend impossible." }
  }
}
if (-not (Test-Path $Python)) { throw "Interpréteur Python introuvable : $Python" }

# --- 2. Base et jeu de démonstration -----------------------------------------------------
if ($Reinitialiser -and (Test-Path $base)) {
  Etape "Suppression de l'ancienne base de démonstration"
  Remove-Item $base
}
Etape "Base de démonstration (backend\resigest_demo.db)"
Push-Location $backend
try {
  $env:DATABASE_URL = $urlBase
  & $Python -m scripts.seed_demo
  if ($LASTEXITCODE -ne 0) { throw "Le jeu de démonstration n'a pas pu être créé." }
}
finally {
  Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
  Pop-Location
}

# --- 3. Dépendances du frontend ----------------------------------------------------------
if (-not (Test-Path (Join-Path $frontend "node_modules"))) {
  Etape "Installation des dépendances du frontend (npm ci)"
  Push-Location $frontend
  try {
    npm ci
    if ($LASTEXITCODE -ne 0) { throw "npm ci a échoué : installez Node.js 20 ou plus." }
  }
  finally { Pop-Location }
}

if ($PreparerSeulement) {
  Write-Host "`nPréparation terminée (serveurs non démarrés)." -ForegroundColor Green
  return
}

# --- 4. Démarrage des serveurs -----------------------------------------------------------
Etape "Démarrage de l'API sur http://127.0.0.1:$PortApi"
$commandeApi = "`$Host.UI.RawUI.WindowTitle = 'ResiGest API'; Set-Location -LiteralPath '$backend'; " +
  "`$env:DATABASE_URL = '$urlBase'; & '$Python' -m uvicorn app.main:app --host 127.0.0.1 --port $PortApi --timeout-keep-alive 75"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $commandeApi | Out-Null

$pret = $false
for ($i = 0; $i -lt 40 -and -not $pret; $i++) {
  Start-Sleep -Milliseconds 500
  try {
    Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$PortApi/openapi.json" -TimeoutSec 2 | Out-Null
    $pret = $true
  }
  catch { }
}
if (-not $pret) { Write-Warning "L'API ne répond pas encore : consultez la fenêtre « ResiGest API »." }

Etape "Démarrage du frontend sur http://localhost:$PortFront"
$commandeFront = "`$Host.UI.RawUI.WindowTitle = 'ResiGest frontend'; Set-Location -LiteralPath '$frontend'; " +
  "`$env:RESIGEST_API_URL = 'http://127.0.0.1:$PortApi'; `$env:PORT = '$PortFront'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $commandeFront | Out-Null

Write-Host ""
Write-Host "ResiGest démarre : ouvrez http://localhost:$PortFront (documentation de l'API : http://127.0.0.1:$PortApi/docs)" -ForegroundColor Green
Write-Host "Comptes fictifs, mot de passe commun Password123! :"
Write-Host "  gestion (DSG) · compta (comptable) · concierge · etudiant1 à etudiant8 (étudiants)"
Write-Host "Photos d'essai pour le passeport de chambre : ia\resultats_demo\photos"
Write-Host "Pour arrêter : fermez les fenêtres « ResiGest API » et « ResiGest frontend »."
