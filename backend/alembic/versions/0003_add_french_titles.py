"""add french titles

Revision ID: 0003
Revises: 0002
Create Date: 2026-09-29

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("media_items", sa.Column("title_fr", sa.Text(), nullable=True))
    op.add_column("media_items", sa.Column("synopsis_fr", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("media_items", "synopsis_fr")
    op.drop_column("media_items", "title_fr")
