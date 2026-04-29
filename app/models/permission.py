import uuid
import enum
from sqlalchemy import Column, String, Enum, ForeignKey
from sqlalchemy.orm import relationship
from ..database import Base


class PermissionLevel(str, enum.Enum):
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


class Permission(Base):
    __tablename__ = "permissions"

    id = Column(String(36), primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    profile_id = Column(String(36), ForeignKey("profiles.id"), nullable=False)
    module = Column(String, nullable=False)  # e.g., 'offers', 'candidatures', 'evaluations', 'interviews', 'profiles'
    level = Column(Enum('read', 'write', 'admin', name='permissionlevel'), nullable=False)

    # Relationships
    profile = relationship("Profile", back_populates="permissions")
