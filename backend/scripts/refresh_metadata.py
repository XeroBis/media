"""Re-fetch every TMDB / Open Library catalog row from its source.

Fills fields added after an item was stored (e.g. `title_fr`, `synopsis_fr`)
and normalizes older rows, whose TMDB data was fetched in the first adder's
language, to the English default + French fields. Covers are left alone.

    uv run python -m scripts.refresh_metadata            # dev DB on localhost:5435
    docker compose exec backend /opt/venv/bin/python -m scripts.refresh_metadata
"""

import logging

from core.database import SessionLocal
from domains.media import catalog, sources
from domains.media.models import MediaItem, MediaSource
from domains.shared import models  # noqa: F401  (registers users for the FK)

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    with SessionLocal() as db:
        items = (
            db.query(MediaItem)
            .filter(MediaItem.source != MediaSource.manual)
            .order_by(MediaItem.id)
            .all()
        )
        refreshed = 0
        for item in items:
            try:
                details = sources.details(item.source, item.type, item.external_id)
            except sources.SourceError as exc:
                logger.warning("Skipped #%d %s: %s", item.id, item.title, exc)
                continue
            catalog.apply_details(item, details)
            db.commit()
            refreshed += 1
            logger.info("#%d %s / %s", item.id, item.title, item.title_fr)
        logger.info("Refreshed %d of %d items", refreshed, len(items))


if __name__ == "__main__":
    main()
