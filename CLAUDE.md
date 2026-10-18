# Media

Personal tracker for books, films and series: what I own, what I've read/watched, and what's on the to-read/to-watch list. Deployed at `media.alanbignon.com` behind the shared `vps-edge` proxy and `auth-service` login — see `vps-edge/documentation/ecosystem.md` for how this repo fits with its siblings (`vps-edge`, `auth-service`, `pokemon_cards`, `workout`).

## Documentation Rule

**Always keep the `documentation/` files in sync with any change made to the project. `documentation/` is the source of truth for this project.**

When you add, change, or remove anything — a feature, an endpoint, a DB column, a business rule, a tech choice, a folder or file — update the relevant doc file(s) before considering the task done:

| What changed | Doc file(s) to update |
|---|---|
| Folder structure, environments, request flow | `architecture.md` |
| DB tables, columns, relationships, business rules | `data-model.md` |
| Tech stack or library choice | `decisions.md` |
| User-facing behavior, validation rules | `features.md` |
| Future possibilities | `ideas.md` |

Do not update docs as a separate follow-up — do it in the same step as the code change.

## Python Tooling Rule

**Always use `uv` for one-off Python commands inside the `backend/` folder** (scripts, dependency management) — never `pip`, `python`, or `python3` directly.

- Run scripts: `uv run python script.py`
- Install dependencies: `uv add <package>`
- Sync dependencies: `uv sync`
- Generate a migration: `uv run alembic revision --autogenerate -m "..."` (needs the dev `db` container up; it's published on `localhost:5435`)
- Tests / lint: `make test`, `make lint`

**The app itself runs via Docker, not `uv run uvicorn`/`uv run alembic upgrade head` directly.** `docker compose up` starts `db`, `backend`, and `frontend`; the backend container's `CMD` runs `alembic upgrade head` then `uvicorn --reload` on every start, so migrations apply automatically.

## Local Dev Ports

Offset from the sibling apps so every dev stack can run at once:

| Service | Host port |
|---|---|
| Postgres | 5435 |
| Backend (FastAPI) | 8300 |
| Frontend (`ng serve`) | 4500 |

## Authentication

No login code lives in this app. In production `vps-edge` runs `auth_request` against `auth-service` and forwards `X-User-Id`/`X-User-Email`/`X-User-Pseudo`/`X-User-Language`; `backend/core/auth.py::get_current_user` trusts those headers and keeps a local `users` shadow row as the FK target. In dev `REQUIRE_AUTH=false` uses a fixed dev user. Full pattern: `auth-service/documentation/decisions.md` — link to it, don't duplicate it.

Every route is private except public share links, which must live under `/api/public/` (backend) and outside the `authGuard` block (frontend routes) — `vps-edge` skips `auth_request` for that prefix only.

## Frontend Development Rule

**When checking whether a frontend change works, check the running `frontend` container's logs (`docker compose logs -f frontend`) instead of running a local build.** The dev `frontend` container runs `ng serve --poll 2000` with the project bind-mounted, so it rebuilds and reports compile errors on save.
