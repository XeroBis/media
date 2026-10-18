from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core.auth import get_current_user
from domains.shared.models import User

router = APIRouter(prefix="/api/users", tags=["users"])


class Me(BaseModel):
    id: int
    email: str
    pseudo: str | None
    # auth-service's language preference, read-only here (the UI follows it).
    language: str | None


@router.get("/me", response_model=Me)
def me(user: User = Depends(get_current_user)):
    return Me(id=user.id, email=user.email, pseudo=user.pseudo, language=user.language)
