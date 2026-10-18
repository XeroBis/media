"""create media tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-09-29

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "media_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "type", sa.Enum("book", "film", "series", name="media_type"), nullable=False
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("original_title", sa.Text(), nullable=True),
        sa.Column("year", sa.SmallInteger(), nullable=True),
        sa.Column("creators", sa.Text(), nullable=True),
        sa.Column(
            "genres",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("synopsis", sa.Text(), nullable=True),
        sa.Column("runtime_minutes", sa.SmallInteger(), nullable=True),
        sa.Column("isbn", sa.Text(), nullable=True),
        sa.Column(
            "season_episode_counts", postgresql.ARRAY(sa.SmallInteger()), nullable=True
        ),
        sa.Column(
            "source",
            sa.Enum("tmdb", "openlibrary", "manual", name="media_source"),
            nullable=False,
        ),
        sa.Column("external_id", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_media_items_source_external_id",
        "media_items",
        ["source", "external_id"],
        unique=True,
        postgresql_where=sa.text("external_id IS NOT NULL"),
    )
    op.create_table(
        "covers",
        sa.Column("media_item_id", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.Text(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(
            ["media_item_id"], ["media_items.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("media_item_id"),
    )
    op.create_table(
        "library_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("media_item_id", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("want", "in_progress", "done", "dropped", name="entry_status"),
            server_default="want",
            nullable=False,
        ),
        sa.Column("rating", sa.SmallInteger(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "owned_formats",
            postgresql.ARRAY(sa.Text()),
            server_default=sa.text("'{}'::text[]"),
            nullable=False,
        ),
        sa.Column("current_season", sa.SmallInteger(), nullable=True),
        sa.Column("current_episode", sa.SmallInteger(), nullable=True),
        sa.Column(
            "added_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("rating BETWEEN 1 AND 10", name="ck_library_entries_rating"),
        sa.ForeignKeyConstraint(
            ["media_item_id"],
            ["media_items.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "media_item_id"),
    )
    op.create_table(
        "reading_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("library_entry_id", sa.Integer(), nullable=False),
        sa.Column("started_on", sa.Date(), nullable=True),
        sa.Column("finished_on", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["library_entry_id"], ["library_entries.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_reading_sessions_library_entry_id"),
        "reading_sessions",
        ["library_entry_id"],
        unique=False,
    )
    op.create_index(
        "uq_reading_sessions_one_open",
        "reading_sessions",
        ["library_entry_id"],
        unique=True,
        postgresql_where=sa.text("finished_on IS NULL"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_reading_sessions_one_open",
        table_name="reading_sessions",
        postgresql_where=sa.text("finished_on IS NULL"),
    )
    op.drop_index(
        op.f("ix_reading_sessions_library_entry_id"), table_name="reading_sessions"
    )
    op.drop_table("reading_sessions")
    op.drop_table("library_entries")
    op.drop_table("covers")
    op.drop_index(
        "uq_media_items_source_external_id",
        table_name="media_items",
        postgresql_where=sa.text("external_id IS NOT NULL"),
    )
    op.drop_table("media_items")
    # drop_table doesn't drop the enum types create_table created implicitly.
    sa.Enum(name="entry_status").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="media_source").drop(op.get_bind(), checkfirst=True)
    sa.Enum(name="media_type").drop(op.get_bind(), checkfirst=True)
