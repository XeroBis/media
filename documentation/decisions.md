# Decisions

## Stack

FastAPI + `uv` + PostgreSQL 16 + Angular, the same stack as `auth-service`, `pokemon_cards` and `workout`, so infrastructure code and conventions are shared across the ecosystem.

The frontend is on Angular 22, ahead of the siblings (still on 19). Angular 19 is no longer supported, and its tooling pulled in deprecated packages and open `npm audit` advisories. Since the frontend was still scaffolding, it was regenerated with a fresh `ng new` rather than upgraded major by major. It uses the Angular 22 defaults: zoneless change detection (no `zone.js`), the `@angular/build` esbuild builder, and Vitest + jsdom for unit tests (Karma/Jasmine are deprecated). Angular 22 needs Node `^22.22.3` or `^24.15`; the `node:22-alpine` images meet that.

The Postgres driver is psycopg 3 (`psycopg[binary]`), not psycopg2: SQLAlchemy 2.1 uses psycopg 3 by default for plain `postgresql://` URLs.

## Authentication

No login code here. `vps-edge`'s `auth_request` validates the session with `auth-service` and forwards `X-User-*` headers; the backend trusts them (`core/auth.py`) and keeps a local `users` shadow row. The frontend's `auth/` folder is ported from `pokemon_cards`: it checks the session and refreshes it against `auth.alanbignon.com` and redirects to its login page. In dev, `environment.development.ts` sets `requireAuth: false`, so the guard and interceptor let everything through on localhost, matching the backend's `REQUIRE_AUTH=false`. The full pattern is documented once in `auth-service/documentation/decisions.md`.

## Private by default, public share links

Everything requires login (like `pokemon_cards`), except future share links under `/api/public/`, which `vps-edge` routes without `auth_request`.

## Media data model

A shared `media_items` catalog plus per-user `library_entries`, rather than one table per user holding both metadata and status. Metadata is stored once, and adding a TMDB or Open Library item someone already added reuses it. This stays clean if a second person or share links ever come in. It's one table with a `type` column for books, films and series, not three tables, because most fields and every personal field are shared between them.

Reads and watches are rows in `reading_sessions` (a history), not a start/finish date pair plus a counter on the entry. That way re-reads keep their own dates, and "finished this year" stats are a simple query.

Books have no page count or page progress. It wouldn't be filled in, so book progress is status only. Series progress is tracked per episode (current season + episode) because "+1 episode" is the main daily action.

Ratings are stored as an integer 1–10 and shown as 0.5–5 stars (half stars, like Letterboxd). This avoids floats in the DB.

## Metadata sources

TMDB for films and series (free API Read Access Token in `TMDB_READ_ACCESS_TOKEN`, sent as a Bearer header so it never appears in logged URLs; its terms require a visible credit) and Open Library for books (no key, open data). Google Books has better coverage of recent and French titles, but it was set aside because it needs a key and has quotas. It remains a possible fallback (`ideas.md`). A manual add form covers anything neither source finds. The backend calls these APIs itself (the browser never talks to them), so the TMDB token stays server-side.

The clients use `httpx` (a runtime dependency) synchronously, like the rest of the backend. TMDB search results don't include directors or creators, so the backend fetches them for the first 10 results in parallel (a small thread pool). For books, Open Library `search.json?q=key:/works/…` calls give authors, year, ISBNs and subjects, and the work record gives the description.

Search result thumbnails are hotlinked from the TMDB / Open Library image CDNs rather than proxied. They're only shown while searching, and nothing is stored until a result is added, so the "no hotlinking" reasoning for covers doesn't apply.

## English and French titles in the catalog

Every TMDB item is fetched twice, in `en-US` and `fr-FR`. `title`/`synopsis` hold the English data and `title_fr`/`synopsis_fr` the French. For books, Open Library's `lang=en` / `lang=fr` search picks an edition per language, and its title is kept only when that edition really is in that language (Open Library falls back to any edition otherwise). This replaces storing the catalog in the language of whoever added an item first. The catalog is shared, so it now serves both languages whoever added it. The same pattern as `pokemon_cards`' `name` / `display_name`: an English default plus a French column, and the display picks the viewer's language.

Other ways to do this were set aside:
- One row per language, which would duplicate the catalog.
- A JSON `titles` map. Only two languages are needed, and plain columns keep search and sort simple SQL.

Genres stay English only, so the library's genre filter doesn't mix languages. French Open Library descriptions don't exist as a separate field, so books have no `synopsis_fr`. Rows added before this change are refreshed with `backend/scripts/refresh_metadata.py`.

## UI language

Like `pokemon_cards`: `@ngx-translate/core` (v18, the first to support Angular 22) with two bundled JSON files (`src/i18n/en.json`, `fr.json`) and a static loader, so there are no extra requests. The language is the `auth-service` account preference (`X-User-Language`, exposed by `GET /api/users/me`). It's read once by an app initializer before the first render, so it's fixed for the session and title pipes can stay pure. There is no in-app toggle: the language belongs to the shared account. Angular's built-in i18n (`$localize`) was set aside because it builds one bundle per language and needs a reload per locale. Route titles are translation keys resolved by a custom `TitleStrategy`. Dates use Angular's `fr` locale data.

## Covers cached in Postgres

Covers are downloaded once when an item is added and stored in a `covers` table (`bytea`), rather than hotlinked from TMDB/Open Library URLs. A Docker volume was also rejected. Hotlinking would depend on those CDNs forever. A volume isn't covered by `vps-edge`'s central backup, which only dumps the database. Covers are small (tens of KB at the sizes fetched), so the DB growth is acceptable for a personal library.

## Tests on a real Postgres

Backend tests run against a separate `media_test` database on the dev Postgres container (created by `tests/conftest.py`), not SQLite, because the schema uses Postgres enums, arrays and partial unique indexes. Tests run with `REQUIRE_AUTH=true` and send `X-User-*` headers, so user isolation goes through the real auth path. TMDB/Open Library are replaced by an `httpx.MockTransport` that fails on any unregistered URL, so no test reaches the real APIs.

## Frontend structure

Pages are lazy-loaded standalone components using signals. API calls return Promises (`firstValueFrom`) and set signals, with no RxJS state. The library's filters live in the URL query string. The styling first used a dark "Movie Night" theme, then switched to the `pokemon_cards` design (same tokens, Inter, header layout and apps link) so the apps in the ecosystem look like one family. Only the brand colour differs, so each app is still easy to tell apart.

The favicon is the app's own mark: a book with a filmstrip on the indigo brand colour, as `public/favicon.svg`. `favicon.ico` (16/32/48) and `apple-touch-icon.png` (180) are rendered from it for browsers and iOS home screens that don't use SVG.

Icons are inline SVGs from one `shared/icon.ts` component (Lucide paths, ISC license, drawn with `currentColor` at 1em), not emoji or text glyphs. Emoji render differently on every platform and not at all without an emoji font. An icon font or package would be a dependency for a dozen icons.

## Schema Migrations

Alembic, one migration per schema change in `backend/alembic/versions/`. `alembic upgrade head` runs automatically on every backend container start (dev and prod).

## Deployment

`vps-edge` terminates TLS and routes `media.alanbignon.com` to the `media-frontend` container on the external `edge_net` network. This app publishes no host ports in prod. Pushing to `main` deploys via `.github/workflows/deploy.yml`. The weekly DB backup is handled centrally by `vps-edge/backups/backup.sh`.
