import logging
import os

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from domains.shared import models

logger = logging.getLogger(__name__)

REQUIRE_AUTH = settings.require_auth
DEV_USER_ID = int(os.getenv("DEV_USER_ID", "1"))
DEV_USER_EMAIL = os.getenv("DEV_USER_EMAIL", "dev@localhost")
DEV_USER_PSEUDO = os.getenv("DEV_USER_PSEUDO") or None
DEV_USER_LANGUAGE = os.getenv("DEV_USER_LANGUAGE", "fr")


def _provision_user(
    db: Session, user_id: int, email: str, pseudo: str | None, language: str | None
) -> models.User:
    """Get-or-create the local shadow row for a session vps-edge already validated.

    `users` exists locally only as an FK target. `email`/`pseudo`/`language`
    are auth-service's canonical fields, refreshed here on every request —
    this app never edits them itself (see documentation/decisions.md's
    "Authentication").
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is not None:
        if user.email != email or user.pseudo != pseudo or user.language != language:
            user.email = email
            user.pseudo = pseudo
            user.language = language
            db.commit()
            db.refresh(user)
        return user

    user = models.User(id=user_id, email=email, pseudo=pseudo, language=language)
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info("Auth: provisioned new local user_id=%d (%s)", user_id, email)
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> models.User:
    """The logged-in user, trusted from vps-edge's `X-User-*` headers.

    Session verification lives entirely in the shared `auth-service`:
    vps-edge's `auth_request` validates the session before proxying here.
    The header check below only guards against the backend being reached
    some other way (e.g. directly on the Docker network, bypassing the edge).
    With REQUIRE_AUTH=false (local dev) a fixed dev user is used instead.
    """
    if not REQUIRE_AUTH:
        return _provision_user(
            db, DEV_USER_ID, DEV_USER_EMAIL, DEV_USER_PSEUDO, DEV_USER_LANGUAGE
        )

    user_id = request.headers.get("x-user-id")
    email = request.headers.get("x-user-email")
    pseudo = request.headers.get("x-user-pseudo") or None
    language = request.headers.get("x-user-language") or None
    if not user_id or not email:
        logger.warning(
            "Auth: request to %s missing X-User-Id/X-User-Email header (bypassed vps-edge?)",
            request.url.path,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials"
        )
    return _provision_user(db, int(user_id), email, pseudo, language)
