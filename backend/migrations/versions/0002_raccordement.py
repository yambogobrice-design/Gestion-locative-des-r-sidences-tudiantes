"""Raccordement des écrans : quitus semestriel, statuts d'instruction, maintenance, US13.

Ajoute, si elles manquent :
- chambre.en_maintenance ;
- etudiant.sexe (contrôle du bâtiment à l'attribution) ;
- demande_logement.motif, demande_logement.date_decision et les statuts
  EN_INSTRUCTION et LISTE_ATTENTE ;
- les tables quitus_semestriel (US06, US12) et analyse_visuelle (US13).

La révision 0001 crée le schéma depuis les modèles courants : sur une base
neuve, tout existe déjà et cette révision ne fait rien.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op

from app import models  # noqa: F401
from app.core.database import Base
from app.models.demande import STATUTS_ACTIFS_SQL

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

STATUTS_DEMANDE = (
    "statut IN ('EN_ATTENTE', 'EN_INSTRUCTION', 'LISTE_ATTENTE', 'VALIDEE', "
    "'ATTRIBUEE', 'REJETEE', 'CLOTUREE')"
)
NOUVELLES_TABLES = ("quitus_semestriel", "analyse_visuelle")


def _colonnes(inspecteur, table: str) -> set[str]:
    return {c["name"] for c in inspecteur.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    postgres = bind.dialect.name == "postgresql"

    if "en_maintenance" not in _colonnes(insp, "chambre"):
        op.add_column(
            "chambre",
            sa.Column(
                "en_maintenance", sa.Boolean(), nullable=False, server_default=sa.false()
            ),
        )
    if "sexe" not in _colonnes(insp, "etudiant"):
        op.add_column("etudiant", sa.Column("sexe", sa.String(1), nullable=True))
        if postgres:
            op.create_check_constraint(
                "ck_etudiant_sexe", "etudiant", "sexe IS NULL OR sexe IN ('M', 'F')"
            )
    colonnes_demande = _colonnes(insp, "demande_logement")
    if "motif" not in colonnes_demande:
        op.add_column(
            "demande_logement", sa.Column("motif", sa.String(500), nullable=True)
        )
    if "date_decision" not in colonnes_demande:
        op.add_column(
            "demande_logement", sa.Column("date_decision", sa.DateTime(), nullable=True)
        )

    # Statuts d'instruction : contraintes CHECK et index de demande active à refaire.
    # SQLite (démonstration locale) ne modifie pas une contrainte existante :
    # recréer alors la base avec « python -m scripts.seed_demo ».
    if postgres:
        anciennes = [
            c
            for c in insp.get_check_constraints("demande_logement")
            if "statut" in (c.get("sqltext") or "")
            and "LISTE_ATTENTE" not in (c.get("sqltext") or "")
        ]
        if anciennes:
            for contrainte in anciennes:
                op.drop_constraint(contrainte["name"], "demande_logement", type_="check")
            op.alter_column(
                "demande_logement",
                "statut",
                type_=sa.String(16),
                existing_type=sa.String(10),
                existing_nullable=False,
            )
            op.create_check_constraint(
                "ck_demande_statut", "demande_logement", STATUTS_DEMANDE
            )
            op.drop_index("uq_demande_active_etudiant_annee", table_name="demande_logement")
            op.create_index(
                "uq_demande_active_etudiant_annee",
                "demande_logement",
                ["etudiant_id", "annee_universitaire"],
                unique=True,
                postgresql_where=sa.text(STATUTS_ACTIFS_SQL),
            )

    for nom in NOUVELLES_TABLES:
        Base.metadata.tables[nom].create(bind=bind, checkfirst=True)


def downgrade() -> None:
    """Retire les tables et colonnes ajoutées. Les demandes passées en
    EN_INSTRUCTION ou LISTE_ATTENTE doivent être reclassées avant."""
    bind = op.get_bind()
    for nom in reversed(NOUVELLES_TABLES):
        Base.metadata.tables[nom].drop(bind=bind, checkfirst=True)
    with op.batch_alter_table("demande_logement") as batch:
        batch.drop_column("date_decision")
        batch.drop_column("motif")
    with op.batch_alter_table("etudiant") as batch:
        if bind.dialect.name == "postgresql":
            batch.drop_constraint("ck_etudiant_sexe", type_="check")
        batch.drop_column("sexe")
    with op.batch_alter_table("chambre") as batch:
        batch.drop_column("en_maintenance")
