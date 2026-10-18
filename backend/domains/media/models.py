"""Media tables: shared catalog, per-user library, sessions and cached covers.

See documentation/data-model.md's "Media tables" and "Business rules".
"""

import enum

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    Enum,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    Text,
    UniqueConstraint,
    exists,
    func,
    select,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import column_property, relationship
from sqlalchemy.sql.sqltypes import TIMESTAMP

from core.database import Base


class MediaType(enum.StrEnum):
    book = "book"
    film = "film"
    series = "series"


class MediaSource(enum.StrEnum):
    tmdb = "tmdb"
    openlibrary = "openlibrary"
    manual = "manual"


class EntryStatus(enum.StrEnum):
    want = "want"
    in_progress = "in_progress"
    done = "done"
    dropped = "dropped"


OWNED_FORMATS = (
    "paperback",
    "hardcover",
    "ebook",
    "audiobook",
    "dvd",
    "bluray",
    "bluray_4k",
    "digital",
)


def _pg_enum(py_enum: type[enum.Enum], name: str) -> Enum:
    return Enum(py_enum, name=name, values_callable=lambda e: [m.value for m in e])


class Cover(Base):
    """Cover image cached at add time (no row = hue placeholder)."""

    __tablename__ = "covers"

    media_item_id = Column(
        Integer, ForeignKey("media_items.id", ondelete="CASCADE"), primary_key=True
    )
    content_type = Column(Text, nullable=False)
    data = Column(LargeBinary, nullable=False)


class MediaItem(Base):
    """Shared catalog row: one per book, film or series, whoever added it."""

    __tablename__ = "media_items"
    __table_args__ = (
        Index(
            "uq_media_items_source_external_id",
            "source",
            "external_id",
            unique=True,
            postgresql_where=text("external_id IS NOT NULL"),
        ),
    )

    id = Column(Integer, primary_key=True)
    type = Column(_pg_enum(MediaType, "media_type"), nullable=False)
    # English (or the source's default) title; `title_fr` is the French one when
    # the source has it. Display: the viewer's language, falling back to `title`.
    title = Column(Text, nullable=False)
    title_fr = Column(Text, nullable=True)
    original_title = Column(Text, nullable=True)
    year = Column(SmallInteger, nullable=True)
    creators = Column(Text, nullable=True)
    genres = Column(
        ARRAY(Text), nullable=False, server_default=text("'{}'::text[]"), default=list
    )
    synopsis = Column(Text, nullable=True)
    synopsis_fr = Column(Text, nullable=True)
    runtime_minutes = Column(SmallInteger, nullable=True)
    isbn = Column(Text, nullable=True)
    season_episode_counts = Column(ARRAY(SmallInteger), nullable=True)
    source = Column(_pg_enum(MediaSource, "media_source"), nullable=False)
    external_id = Column(Text, nullable=True)
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Whether a cached cover exists, without loading the bytea.
    has_cover = column_property(
        exists(select(1).where(Cover.media_item_id == id).scalar_subquery())
    )


class LibraryEntry(Base):
    """A user's relation to a catalog item: status, rating, notes, ownership."""

    __tablename__ = "library_entries"
    __table_args__ = (
        UniqueConstraint("user_id", "media_item_id"),
        # 1-10 = 0.5-5 stars (half stars)
        CheckConstraint("rating BETWEEN 1 AND 10", name="ck_library_entries_rating"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    media_item_id = Column(Integer, ForeignKey("media_items.id"), nullable=False)
    status = Column(
        _pg_enum(EntryStatus, "entry_status"),
        nullable=False,
        default=EntryStatus.want,
        server_default=EntryStatus.want.value,
    )
    rating = Column(SmallInteger, nullable=True)
    notes = Column(Text, nullable=True)
    owned_formats = Column(
        ARRAY(Text), nullable=False, server_default=text("'{}'::text[]"), default=list
    )
    current_season = Column(SmallInteger, nullable=True)
    current_episode = Column(SmallInteger, nullable=True)
    added_at = Column(
        TIMESTAMP(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at = Column(
        TIMESTAMP(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    media_item = relationship(MediaItem, lazy="joined")
    sessions = relationship(
        "ReadingSession",
        back_populates="entry",
        cascade="all, delete-orphan",
        passive_deletes=True,
        # Open session first, then most recently finished.
        order_by="(ReadingSession.finished_on.desc().nulls_first(), "
        "ReadingSession.started_on.desc().nulls_last(), ReadingSession.id.desc())",
    )


class ReadingSession(Base):
    """One read / watch of an entry (also used for films and series)."""

    __tablename__ = "reading_sessions"
    __table_args__ = (
        # At most one open session per entry.
        Index(
            "uq_reading_sessions_one_open",
            "library_entry_id",
            unique=True,
            postgresql_where=text("finished_on IS NULL"),
        ),
    )

    id = Column(Integer, primary_key=True)
    library_entry_id = Column(
        Integer,
        ForeignKey("library_entries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_on = Column(Date, nullable=True)
    finished_on = Column(Date, nullable=True)

    entry = relationship(LibraryEntry, back_populates="sessions")
