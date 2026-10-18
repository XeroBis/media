import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from domains.health import router as health
from domains.media import router as media
from domains.users import router as users

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)

# Schema is managed by Alembic migrations (run via `alembic upgrade head`
# before the app starts, see Dockerfile / docker-compose.prod.yml) rather
# than created here.

app = FastAPI(title="Media")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(media.router)
app.include_router(users.router)
