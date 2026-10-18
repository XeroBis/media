# Data Model

## `users`

Local shadow of an `auth-service` user, provisioned on first request by `core/auth.py::get_current_user`. Exists only as an FK target; `email`, `pseudo` and `language` are refreshed from `auth-service`'s headers on every request and never edited here.

| Column | Type | Notes |
|---|---|---|
| `id` | integer PK | auth-service's user id (not autoincrement) |
| `email` | text, unique | |
| `pseudo` | text, nullable | |
| `language` | text, nullable | |
| `created_at` | timestamptz | default `now()` |

## Media tables

Migrations `0002_create_media_tables` and `0003_add_french_titles`, models in `backend/domains/media/models.py`. Metadata lives once in a shared catalog (`media_items`); everything personal (status, rating, notes, ownership, progress) lives in a per-user `library_entries` row. Each read/watch is a `reading_sessions` row.

### `media_items`

Shared catalog: one row per book, film or series, whoever added it.

| Column | Type | Notes |
|---|---|---|
| `id` | integer PK | |
| `type` | enum `book` / `film` / `series` | |
| `title` | text | English title, or the source's default when it has no English one: TMDB `en-US`, an Open Library English edition's title else the work's own title, or as typed for `manual` |
| `title_fr` | text, nullable | French title when the source has one: TMDB `fr-FR` (which is the original title when TMDB has no translation), or a French Open Library edition's title. Null for `manual` |
| `original_title` | text, nullable | when it differs from `title` (TMDB only) |
| `year` | smallint, nullable | publication / release / first air year |
| `creators` | text, nullable | author(s) for books, director(s) for films, creator(s) for series; comma-separated display string |
| `genres` | text[] | default `{}`. TMDB genre names (English), or up to 5 Open Library subjects (`genre:` tagged ones first, library/list noise filtered out) |
| `synopsis` | text, nullable | English (TMDB `en-US`, or the Open Library work's description) |
| `synopsis_fr` | text, nullable | French synopsis from TMDB `fr-FR`; null for books and manual items |
| `runtime_minutes` | smallint, nullable | films only |
| `isbn` | text, nullable | books only |
| `season_episode_counts` | smallint[], nullable | series only; index 0 = season 1. From TMDB (specials and trailing announced seasons with 0 episodes are left out), null for manual series |
| `source` | enum `tmdb` / `openlibrary` / `manual` | |
| `external_id` | text, nullable | TMDB id (e.g. `603`) or Open Library work id without the `/works/` prefix (e.g. `OL20893680W`); null for `manual` |
| `created_by_user_id` | integer FK → `users.id` | who first added it |
| `created_at` / `updated_at` | timestamptz | |

Unique index `uq_media_items_source_external_id` on `(source, external_id)` where `external_id` is not null, so adding the same TMDB/Open Library item twice reuses the existing row. Books have **no page count**: book progress is tracked by status only.

### `covers`

Cover image cached at add time, kept in Postgres so the central DB backup includes it.

| Column | Type | Notes |
|---|---|---|
| `media_item_id` | integer PK, FK → `media_items.id` (cascade delete) | |
| `content_type` | text | e.g. `image/jpeg` |
| `data` | bytea | |

No row = the frontend draws the generated hue placeholder.

### `library_entries`

A user's relation to a catalog item.

| Column | Type | Notes |
|---|---|---|
| `id` | integer PK | |
| `user_id` | integer FK → `users.id` | |
| `media_item_id` | integer FK → `media_items.id` | |
| `status` | enum `want` / `in_progress` / `done` / `dropped` | default `want` |
| `rating` | smallint, nullable | 1–10 = 0.5–5 stars (half stars); null = unrated |
| `notes` | text, nullable | |
| `owned_formats` | text[] | default `{}` = not owned. Values: `paperback`, `hardcover`, `ebook`, `audiobook`, `dvd`, `bluray`, `bluray_4k`, `digital` |
| `current_season` | smallint, nullable | series only |
| `current_episode` | smallint, nullable | series only; last episode watched in `current_season` (0 = none yet) |
| `added_at` / `updated_at` | timestamptz | |

Unique `(user_id, media_item_id)`. Check `ck_library_entries_rating`: `rating BETWEEN 1 AND 10`.

### `reading_sessions`

One read / watch of an entry (despite the name, also used for films and series). Re-reads and re-watches are extra rows.

| Column | Type | Notes |
|---|---|---|
| `id` | integer PK | |
| `library_entry_id` | integer FK → `library_entries.id` (cascade delete) | |
| `started_on` | date, nullable | |
| `finished_on` | date, nullable | null = still open |

Partial unique index `uq_reading_sessions_one_open` on `library_entry_id` where `finished_on` is null enforces the one-open-session rule in the database too.

## Business rules

- **At most one open session** (`finished_on` null) per entry.
- **Start** (from `want`, `done` or `dropped`; refused when already `in_progress`): status → `in_progress`. Opens a session with `started_on = today`, unless one is already open (resuming a dropped item reuses its open session). For series, a new session resets progress to S1 E0.
- **Finish** (from any status but `done`): status → `done`, the open session gets `finished_on = today` (a session with no start date is created if none is open).
- **Drop** (from `want` or `in_progress`): status → `dropped`; the open session stays open.
- **+1 episode** (series, `in_progress`): `current_episode + 1`. When the season's episode count is known and already reached, it moves to the next season, episode 1. After the last known episode of the last season, the app offers **Finish** instead of auto-finishing (new seasons may come). With unknown counts (manual series, or a season past the known ones set by hand after a new season aired) it just increments; the season is changed by hand. Refused transitions return 409.
- Past sessions can be added, edited and deleted on the detail page; `finished_on` must not be before `started_on`. Editing sessions never changes the entry's status.
- **Initial status** on add goes through the same transitions from `want` (e.g. adding as Done records a finish-only session today).
- **Series progress** (the ring) = episodes of earlier seasons + current episode, over the sum of all seasons. Only shown when every season's count is known.
- **Displayed title** = `title_fr` for French viewers when set, else `title` (same for `synopsis_fr` / `synopsis`). Text search matches `title`, `title_fr`, `original_title` and `creators`; the title sort uses the displayed title.
- "Today" is the server's date (UTC in the containers).
- **"This year" stats** count sessions whose `finished_on` falls in the current calendar year, per type.
- Removing an entry deletes its sessions but keeps the catalog `media_items` row.
