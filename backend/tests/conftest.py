import os

# Must happen before `core.*`/`app` are imported anywhere: settings and the
# engine are built from the environment at import time.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://media:media@localhost:5435/media_test"
)
# Real header-based auth, so tests can act as different users.
os.environ["REQUIRE_AUTH"] = "true"
os.environ["TMDB_READ_ACCESS_TOKEN"] = "test-token"

import httpx  # noqa: E402
import psycopg  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from core import database  # noqa: E402
from domains.media import models as media_models  # noqa: E402,F401
from domains.media.sources import http as source_http  # noqa: E402
from domains.shared import models  # noqa: E402,F401


def _create_test_database() -> None:
    url = database.engine.url
    with psycopg.connect(
        dbname="postgres",
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        autocommit=True,
    ) as conn:
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (url.database,)
        ).fetchone()
        if not exists:
            conn.execute(f'CREATE DATABASE "{url.database}"')


_create_test_database()
database.Base.metadata.drop_all(bind=database.engine)
database.Base.metadata.create_all(bind=database.engine)

import app  # noqa: E402 -- safe to import now that the schema exists

USER_1 = {"X-User-Id": "1", "X-User-Email": "one@test", "X-User-Language": "fr"}
USER_2 = {"X-User-Id": "2", "X-User-Email": "two@test"}


@pytest.fixture(autouse=True)
def _clean_tables():
    yield
    with database.engine.begin() as conn:
        for table in reversed(database.Base.metadata.sorted_tables):
            conn.execute(table.delete())


class FakeWeb:
    """Stands in for TMDB/Open Library: tests register responses per path.

    Any request without a registered response fails the test, so nothing
    ever reaches the real APIs.
    """

    def __init__(self):
        self.routes: dict[str, httpx.Response] = {}
        self.requests: list[httpx.Request] = []

    def json(self, url: str, data) -> None:
        self.routes[url] = httpx.Response(200, json=data)

    def image(self, url: str, data: bytes = b"\xff\xd8fake-jpeg") -> None:
        self.routes[url] = httpx.Response(
            200, content=data, headers={"content-type": "image/jpeg"}
        )

    def handle(self, request: httpx.Request) -> httpx.Response:
        """Routes are `host/path`, optionally with `?language=` (TMDB) or
        `?lang=` (Open Library) to answer per language."""
        self.requests.append(request)
        key = f"{request.url.host}{request.url.path}"
        params = request.url.params
        for name in ("language", "lang"):
            if name in params and f"{key}?{name}={params[name]}" in self.routes:
                return self.routes[f"{key}?{name}={params[name]}"]
        if key not in self.routes:
            raise AssertionError(f"Unexpected external request: {request.url}")
        return self.routes[key]


@pytest.fixture(autouse=True)
def web(monkeypatch):
    fake = FakeWeb()
    monkeypatch.setattr(source_http, "transport", httpx.MockTransport(fake.handle))
    return fake


@pytest.fixture
def client():
    with TestClient(app.app, headers=USER_1) as c:
        yield c


@pytest.fixture
def other_client():
    with TestClient(app.app, headers=USER_2) as c:
        yield c


# --- fake source payloads ----------------------------------------------------

TMDB = "api.themoviedb.org/3"
TMDB_IMG = "image.tmdb.org/t/p"


def tmdb_series(web: FakeWeb, tmdb_id: int, counts: list[int], title="Show"):
    """Register a TMDB series; `counts` = episodes per season (plus specials
    and an announced empty season, which must be ignored)."""
    seasons = [{"season_number": 0, "episode_count": 3}]
    seasons += [
        {"season_number": n, "episode_count": c} for n, c in enumerate(counts, 1)
    ]
    seasons.append({"season_number": len(counts) + 1, "episode_count": 0})
    web.json(f"{TMDB}/tv/{tmdb_id}?language=fr-FR", {"name": title, "overview": ""})
    web.json(
        f"{TMDB}/tv/{tmdb_id}?language=en-US",
        {
            "name": title,
            "original_name": title,
            "first_air_date": "2022-02-17",
            "overview": "Office workers.",
            "genres": [{"name": "Drame"}],
            "created_by": [{"name": "Dan Erickson"}],
            "seasons": seasons,
            "poster_path": f"/tv{tmdb_id}.jpg",
        },
    )
    web.image(f"{TMDB_IMG}/w342/tv{tmdb_id}.jpg")


def tmdb_film(
    web: FakeWeb,
    tmdb_id: int,
    title="The Matrix",
    title_fr="Matrix",
    original="The Matrix",
):
    web.json(
        f"{TMDB}/movie/{tmdb_id}?language=fr-FR",
        {"title": title_fr, "original_title": original, "overview": "Néo."},
    )
    web.json(
        f"{TMDB}/movie/{tmdb_id}?language=en-US",
        {
            "title": title,
            "original_title": original,
            "release_date": "1999-03-31",
            "overview": "Neo.",
            "runtime": 136,
            "genres": [{"name": "Action"}, {"name": "Science-Fiction"}],
            "poster_path": f"/m{tmdb_id}.jpg",
            "credits": {
                "crew": [
                    {"job": "Director", "name": "Lana Wachowski"},
                    {"job": "Director", "name": "Lilly Wachowski"},
                    {"job": "Producer", "name": "Joel Silver"},
                ]
            },
        },
    )
    web.image(f"{TMDB_IMG}/w342/m{tmdb_id}.jpg")


@pytest.fixture
def add_series(client, web):
    def _add(counts: list[int], tmdb_id: int = 100, **body) -> dict:
        tmdb_series(web, tmdb_id, counts)
        r = client.post(
            "/api/library/from-search",
            json={"source": "tmdb", "external_id": str(tmdb_id), "type": "series"}
            | body,
        )
        assert r.status_code == 201, r.text
        return r.json()

    return _add


@pytest.fixture
def add_manual(client):
    def _add(type="book", title="Manual", **body) -> dict:
        r = client.post(
            "/api/library/manual", json={"type": type, "title": title} | body
        )
        assert r.status_code == 201, r.text
        return r.json()

    return _add
