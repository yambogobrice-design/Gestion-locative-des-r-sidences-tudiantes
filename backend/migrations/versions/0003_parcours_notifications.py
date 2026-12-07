"""Parcours et notifications : preuve de paiement, dossier valide, statut ANNULEE.

Ajoute, si elles manquent :
- la table notification (cloche du tableau de bord, US13) ;
- quitus_semestriel.preuve_paiement (pièce jointe consultée par la comptabilité) ;
- attribution.dossier_valide (validation du dossier par le concierge) ;
- le statut ANNULEE dans la contrainte CHECK de demande_logement.statut.

Comme la révision 0002 : sur une base créée par les modèles courants, tout
existe déjà et cette révision ne fait rien.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op

from app import models  # noqa: F401
from app.core.database import Base

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

STATUTS_DEMANDE = (
    "statut IN ('EN_ATTENTE', 'EN_INSTRUCTION', 'LISTE_ATTENTE', 'VALIDEE', "
    "'ATTRIBUEE', 'REJETEE', 'ANNULEE', 'CLOTUREE')"
)
STATUTS_DEMANDE_AVANT = (
    "statut IN ('EN_ATTENTE', 'EN_INSTRUCTION', 'LISTE_ATTENTE', 'VALIDEE', "
    "'ATTRIBUEE', 'REJETEE', 'CLOTUREE')"
)


def _colonnes(inspecteur, table: str) -> set[str]:
    return {c["name"] for c in inspecteur.get_columns(table)}


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    postgres = bind.dialect.name == "postgresql"

    # Table notification créée depuis le modèle (id, destinataire, type, message,
    # entité concernée, lecture, date) et son index destinataire + lecture.
    Base.metadata.tables["notification"].create(bind=bind, checkfirst=True)

    if "preuve_paiement" not in _colonnes(insp, "quitus_semestriel"):
        op.add_column(
            "quitus_semestriel",
            sa.Column("preuve_paiement", sa.String(255), nullable=True),
        )
    if "dossier_valide" not in _colonnes(insp, "attribution"):
        op.add_column(
            "attribution",
            sa.Column(
                "dossier_valide", sa.Boolean(), nullable=False, server_default=sa.false()
            ),
        )

    # Statut ANNULEE : contrainte CHECK à refaire. SQLite (démonstration locale)
    # ne modifie pas une contrainte existante : recréer alors la base avec
    # « python -m scripts.seed_demo ».
    if postgres:
        anciennes = [
            c
            for c in insp.get_check_constraints("demande_logement")
            if "statut" in (c.get("sqltext") or "")
            and "ANNULEE" not in (c.get("sqltext") or "")
        ]
        if anciennes:
            for contrainte in anciennes:
                op.drop_constraint(contrainte["name"], "demande_logement", type_="check")
            op.create_check_constraint(
                "ck_demande_statut", "demande_logement", STATUTS_DEMANDE
            )


def downgrade() -> None:
    """Retire la table et les colonnes ajoutées. Les demandes passées à ANNULEE
    doivent être reclassées avant."""
    bind = op.get_bind()
    with op.batch_alter_table("demande_logement") as batch:
        if bind.dialect.name == "postgresql":
            batch.drop_constraint("ck_demande_statut", type_="check")
            batch.create_check_constraint(
                "ck_demande_statut", "demande_logement", STATUTS_DEMANDE_AVANT
            )
    with op.batch_alter_table("attribution") as batch:
        batch.drop_column("dossier_valide")
    with op.batch_alter_table("quitus_semestriel") as batch:
        batch.drop_column("preuve_paiement")
    Base.metadata.tables["notification"].drop(bind=bind, checkfirst=True)
