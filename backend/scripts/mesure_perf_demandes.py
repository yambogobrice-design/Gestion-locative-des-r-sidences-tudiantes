"""Mesure de performance de GET /api/v1/demandes (L4 B.7, ENF-03).

Crée une base SQLite jetable de 1 000 demandes fictives, puis relève pour une page de
20 et de 100 lignes le nombre de requêtes SQL et le temps de réponse (25 appels après
échauffement : médiane et 95e centile).

Lancement (depuis backend/) :
    python -m scripts.mesure_perf_demandes [chemin_base.db]
"""

import os
import statistics
import sys
import tempfile
import time
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir()) / "resigest-perf.db"
BASE.unlink(missing_ok=True)
# La base doit être choisie avant tout import de l'application.
os.environ["DATABASE_URL"] = f"sqlite:///{BASE.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import event  # noqa: E402

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import create_access_token, hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Campus, DemandeLogement, Etudiant, Utilisateur  # noqa: E402
from app.models.enums import Role, StatutDemande, TypeChambre  # noqa: E402

NB_DEMANDES = 1000
NB_APPELS = 25


def preparer_base() -> dict:
    """Insère un campus, un gestionnaire et NB_DEMANDES demandes ; renvoie l'en-tête du gestionnaire."""
    Base.metadata.create_all(engine)
    db = SessionLocal()
    campus = Campus(nom="Ouagadougou", localisation="Rue de la Science")
    db.add(campus)
    db.flush()
    mdp = hash_password("demo")
    gestion = Utilisateur(identifiant="gestion", nom="G", prenom="G", email="gestion@example.org",
                          mot_de_passe_hash=mdp, role=Role.GESTIONNAIRE_DSG)
    db.add(gestion)
    for i in range(NB_DEMANDES):
        user = Utilisateur(identifiant=f"e{i}", nom=f"NOM{i}", prenom="P", email=f"e{i}@example.org",
                           mot_de_passe_hash=mdp, role=Role.ETUDIANT)
        db.add(user)
        db.flush()
        db.add(Etudiant(utilisateur_id=user.id, matricule=f"2026-{i:04d}", annee_academique="2026-2027",
                        autorisation_acces_valide=True))
        db.add(DemandeLogement(reference_suivi=f"DEM-2026-{i:06d}", etudiant_id=user.id, campus_id=campus.id,
                               annee_universitaire="2026-2027", type_chambre_souhaite=TypeChambre.SIMPLE,
                               avec_caution=True, statut=StatutDemande.EN_ATTENTE,
                               date_depot=datetime(2026, 11, 1) + timedelta(minutes=i)))
    db.commit()
    entete = {"Authorization": f"Bearer {create_access_token(gestion.id, gestion.role.value)}"}
    db.close()
    return entete


def main() -> None:
    entete = preparer_base()
    requetes = {"n": 0}

    @event.listens_for(engine, "before_cursor_execute")
    def _compter(*_):
        requetes["n"] += 1

    client = TestClient(app)
    for taille in (20, 100):
        url = f"/api/v1/demandes?taille={taille}"
        for _ in range(3):  # échauffement
            assert client.get(url, headers=entete).status_code == 200
        requetes["n"] = 0
        corps = client.get(url, headers=entete).json()
        nb_requetes = requetes["n"]
        assert len(corps["items"]) == taille and corps["total"] == NB_DEMANDES
        temps = []
        for _ in range(NB_APPELS):
            debut = time.perf_counter()
            client.get(url, headers=entete)
            temps.append((time.perf_counter() - debut) * 1000)
        temps.sort()
        p95 = temps[int(0.95 * NB_APPELS) - 1]
        print(f"taille={taille:3d}  requetes_SQL={nb_requetes:3d}  "
              f"mediane={statistics.median(temps):6.1f} ms  p95={p95:6.1f} ms")


if __name__ == "__main__":
    main()
