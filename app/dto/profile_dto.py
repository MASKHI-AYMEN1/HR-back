from pydantic import BaseModel
from typing import List, Optional


class PermissionBase(BaseModel):
    module: str
    level: str  # 'read', 'write', 'admin'


class PermissionCreate(PermissionBase):
    pass


class PermissionResponse(PermissionBase):
    id: str
    profile_id: str

    class Config:
        from_attributes = True


class ProfileBase(BaseModel):
    name: str
    description: Optional[str] = None


class ProfileCreate(ProfileBase):
    permissions: List[PermissionCreate] = []


class ProfileUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    permissions: Optional[List[PermissionCreate]] = None


class ProfileResponse(ProfileBase):
    id: str
    permissions: List[PermissionResponse] = []

    class Config:
        from_attributes = True


class ProfileListResponse(BaseModel):
    profiles: List[ProfileResponse]
    total: int
