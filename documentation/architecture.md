# Architecture

## Overview

A personal tracker for books, films and series. Deployed to `media.alanbignon.com` on the shared VPS, behind the `vps-edge` reverse proxy and the shared `auth-service` login. Database, backend and frontend are orchestrated with Docker Compose in both dev and production.

## Folder Structure

```
media/
├── docker-compose.yml         # Dev: db + backend (uvicorn --reload, bind-mounted) + frontend (ng serve)
├── docker-compose.prod.yml    # Prod: same services, frontend built to static nginx and joined to edge_net
├── .env.template              # POSTGRES_PASSWORD (prod) and TMDB_READ_ACCESS_TOKEN (dev + prod)
├── Makefile                   # up/build/down/logs/lint/test/f-test/hooks
├── .claude/skills/plan-and-document/  # Claude Code skill: ask clarifying questions, then update documentation/ for any proposed change
├── .githooks/pre-commit       # ruff + black on staged backend files (enable with `make hooks`)
├── .github/workflows/         # lint.yml (ruff/black), deploy.yml (ssh to VPS, git pull, compose up)
├── backend/
│   ├── Dockerfile             # python:3.14-slim + uv; venv at /opt/venv; runs alembic upgrade then uvicorn
│   ├── pyproject.toml / uv.lock
│   ├── app.py                 # FastAPI app, CORS, router registration
│   ├── core/
│   │   ├── config.py          # Env-backed settings (DATABASE_URL, REQUIRE_AUTH, CORS_ORIGINS, TMDB_READ_ACCESS_TOKEN)
│   │   ├── database.py        # SQLAlchemy engine, SessionLocal, Base, get_db
│   │   └── auth.py            # get_current_user: trusts vps-edge's X-User-* headers
│   ├── domains/               # One package per business capability, each with its own router
│   │   ├── health/router.py   # GET /api/health
│   │   ├── media/             # Books, films, series: catalog, library, sessions, covers
│   │   │   ├── models.py      # media_items, covers, library_entries, reading_sessions + enums
│   │   │   ├── schemas.py     # Pydantic request/response models
│   │   │   ├── catalog.py     # apply_details: source data → catalog row (add and refresh)
│   │   │   ├── rules.py       # Status transitions, +1 episode, series progress (pure, no DB/HTTP)
│   │   │   ├── router.py      # /api/search, /api/library/…, /api/media/{id}/cover, /api/dashboard
│   │   │   └── sources/       # External metadata: tmdb.py, openlibrary.py, shared httpx client (http.py), normalized types
│   │   ├── users/router.py    # GET /api/users/me (account language for the UI)
│   │   └── shared/models.py   # ORM models (User shadow table)
│   ├── alembic.ini
│   ├── scripts/refresh_metadata.py  # Re-fetch every TMDB / Open Library catalog row (e.g. to fill new columns)
│   ├── alembic/versions/      # One migration per schema change
│   └── tests/                 # pytest on a separate `media_test` DB (dev Postgres); external HTTP is faked via httpx.MockTransport
└── frontend/                  # Angular 22 (standalone, zoneless), created with `ng new`; tests run on Vitest
    ├── Dockerfile.dev         # ng serve on 0.0.0.0, bind-mounted for live reload
    ├── Dockerfile             # Multi-stage: ng build → nginx serving the static output
    ├── nginx.conf             # Prod: serves the build, proxies /api/ to backend (plain HTTP)
    ├── public/                # favicon.svg (+ favicon.ico, apple-touch-icon.png rendered from it)
    └── src/
        ├── i18n/              # en.json / fr.json UI translations (ngx-translate, bundled)
        ├── environments/      # environment.ts (prod, relative /api, requireAuth) / environment.development.ts (localhost:8300, no auth)
        └── app/
            ├── app.ts         # Shell: fixed header (nav + apps link to auth-service, menu button on phones), router outlet, TMDB/Open Library credit
            ├── auth/          # auth.service/interceptor/guard — talk to auth-service, not this backend
            ├── i18n/          # language.ts: account language (app initializer), static loader, translated page titles, localTitle/localSynopsis pipes
            ├── media/         # models.ts (API types), media-api.ts (HttpClient calls), labels.ts (translation keys for types/statuses/formats, hue, progress)
            ├── shared/        # icon (inline SVG set), poster (cover or hue placeholder), quick-actions, star-rating
            └── pages/         # library (grid + filters, also the landing page), add (search + manual), entry (item detail)
```

## Environments

| | Dev | Prod |
|---|---|---|
| Frontend | `ng serve` on `localhost:4500` | nginx static build, container `media-frontend` on `edge_net` |
| Backend | `localhost:8300`, `REQUIRE_AUTH=false` | only reachable through the frontend nginx |
| DB | Postgres 16 on `localhost:5435` (`media`/`media`) | Postgres 16, password from `.env` |

## Request Flow (production)

1. Browser → `vps-edge` nginx (443, TLS) for `media.alanbignon.com`.
2. For `/api/...` (except `/api/public/...`), `vps-edge` runs `auth_request` against `auth-service`. Unauthenticated requests get a plain 401 and never reach this app: the frontend's interceptor then refreshes the session against `auth.alanbignon.com` and retries, or sends the browser to the login page. Unlike `pokemon_cards`, there's no 302 to `alanbignon.com`, which an XHR couldn't follow cross-origin. Authenticated requests get `X-User-*` headers attached. The server block is in `vps-edge/nginx.conf`, and the go-live order (DNS → cert → app → auth-service CORS → edge) is in `vps-edge/documentation/deployment.md`.
3. `vps-edge` proxies to `media-frontend:80` over `edge_net`; this app's own nginx serves the Angular build and forwards `/api/` to `backend:8000`.
4. Login/refresh happen cross-origin against `auth.alanbignon.com` (cookies scoped to `.alanbignon.com`).

**External APIs:** the backend, not the browser, calls TMDB (films, series; Read Access Token in `TMDB_READ_ACCESS_TOKEN`) and Open Library (books) for search and details, and downloads covers into Postgres when an item is added. The frontend only ever calls `/api/`.

Search result thumbnails are the one exception: they're `<img>` tags pointing straight at TMDB's / Open Library's image CDNs (small sizes), since nothing is stored until a result is added. Stored covers are always served from `/api/media/{id}/cover`.

## API

All under `/api/`, all private (`get_current_user`); every library route is scoped to the current user and returns 404 for anyone else's entry.

| Route | Purpose |
|---|---|
| `GET /search?type=&q=` | TMDB / Open Library search, titles in the viewer's language; each result says if it's already in the library (`library_entry_id`) |
| `POST /library/from-search` | Add a search result (201), or return the existing entry (200) |
| `POST /library/manual` | Manual add |
| `GET /library?type=&status=&owned=&genre=&q=&sort=` | Filtered, sorted list |
| `GET /library/genres` | Distinct genres in the user's library |
| `GET / PATCH / DELETE /library/{id}` | Detail; partial update (rating, notes, owned_formats, current_season/episode); remove |
| `POST /library/{id}/start\|finish\|drop\|next-episode` | Status actions (409 when not allowed) |
| `POST /library/{id}/sessions`, `PUT / DELETE /library/{id}/sessions/{sid}` | Session history |
| `GET /media/{id}/cover` | Cached cover bytes, `Cache-Control: private, max-age=31536000, immutable` |
| `GET /users/me` | The current user (id, email, pseudo, language), for the UI language |
| `GET /dashboard` | In progress, up next, this-year stats (not used by the frontend since the home page was removed) |

**Public exception:** share links live under `/api/public/` (backend) and a route outside `authGuard` (frontend), the only paths `vps-edge` doesn't gate.
