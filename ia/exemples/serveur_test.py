"""Serveur de TEST du Passeport intelligent de chambre (US13).

Ajoute à l'API d'exemple une page de test (concierge et gestionnaire DSG) et
les photos fictives de la démonstration. Profil simulé : ne pas déployer.

Depuis le dossier ia/ :
    python -m uvicorn exemples.serveur_test:app --port 8013
puis ouvrir http://127.0.0.1:8013/
"""
from __future__ import annotations

import contextlib
import io
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from exemples.route_fastapi_exemple import PROPOSITIONS, app
from passeport_chambre.__main__ import main as commandes

DOSSIER_PAGE = Path(__file__).with_name("page_test")
DOSSIER_DEMO = Path(__file__).resolve().parents[1] / "resultats_demo"

# Photos fictives : générées une fois si la démonstration n'a pas encore été lancée
if not (DOSSIER_DEMO / "manifeste.json").is_file():
    with contextlib.redirect_stdout(io.StringIO()):
        commandes(["demo", "--dossier", str(DOSSIER_DEMO)])


@app.get("/", include_in_schema=False)
def page_test():
    return FileResponse(DOSSIER_PAGE / "index.html")


@app.post("/demo/reinitialiser", include_in_schema=False)
def reinitialiser():
    """Efface les propositions en mémoire pour recommencer un essai."""
    PROPOSITIONS.clear()
    return {"ok": True}


@app.get("/demo/manifeste", include_in_schema=False)
def manifeste_demo():
    return FileResponse(DOSSIER_DEMO / "manifeste.json")


app.mount("/page", StaticFiles(directory=DOSSIER_PAGE), name="page")
app.mount("/demo/fichiers", StaticFiles(directory=DOSSIER_DEMO), name="demo")
