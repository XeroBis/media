"""Shared httpx client for the metadata sources.

Tests replace `transport` with an `httpx.MockTransport`, so no test ever
reaches TMDB or Open Library.
"""

import httpx

USER_AGENT = "media-tracker/0.1 (media.alanbignon.com)"
TIMEOUT = httpx.Timeout(10.0)

transport: httpx.BaseTransport | None = None


class SourceError(Exception):
    """The external source failed or is not configured."""


def client(**kwargs) -> httpx.Client:
    headers = {"User-Agent": USER_AGENT, **kwargs.pop("headers", {})}
    return httpx.Client(
        transport=transport,
        timeout=TIMEOUT,
        follow_redirects=True,
        headers=headers,
        **kwargs,
    )
