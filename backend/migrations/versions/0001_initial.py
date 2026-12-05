"""Schéma initial du MLD L2 §5.2 (tables campus à journal_audit).

Revision ID: 0001
Revises:
Create Date: 2026-12-05
"""

from alembic import op

from app import models  # noqa: F401
from app.core.database import Base

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Crée l'ensemble du schéma à partir des modèles SQLAlchemy.

    Le schéma initial étant défini intégralement par les modèles, on délègue
    la création à Base.metadata. Les évolutions ultérieures passeront par
    `alembic revision --autogenerate` sur une base PostgreSQL.
    """
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
