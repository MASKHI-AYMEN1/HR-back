import uuid
import sqlalchemy as sa
from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from ..database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    email = Column(String, unique=True, index=True, nullable=False)
    login = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    roles = Column(String, nullable=False, default="User")
    photo = Column(String, nullable=True)
    profile_id = Column(String(36), ForeignKey("profiles.id"), nullable=True)
    refresh_token = Column(String, nullable=True)
    refresh_token_expires = Column(DateTime, nullable=True)

    # Relationships
    profile = relationship("Profile", back_populates="users")

    # soft delete
    is_deleted = Column(sa.Boolean(), nullable=False, default=False)
    date_deleted = Column(DateTime, nullable=True)
    deleted_by = Column(String(36), nullable=True)
