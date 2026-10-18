from sqlalchemy import Column, Integer, Text, func
from sqlalchemy.sql.sqltypes import TIMESTAMP

from core.database import Base


class User(Base):
    """Local shadow of an auth-service user, kept only as an FK target."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=False)
    email = Column(Text, nullable=False, unique=True)
    pseudo = Column(Text, nullable=True)
    language = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
