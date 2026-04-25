from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_serializer
from typing import Optional, List, Dict
from datetime import datetime


class UserDTO(BaseModel):
    id: Optional[str] = None
    first_name: Optional[str] = Field(None, alias="first_name")
    last_name: Optional[str] = Field(None, alias="last_name")
    email: EmailStr
    login: str
    roles: List[str] = []
    photo: Optional[str] = None
    profile_id: Optional[str] = Field(None, alias="profileId")
    profile_name: Optional[str] = Field(None, alias="profileName")
    permissions: Optional[Dict[str, str]] = {}  # {module: level}

    # soft delete
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
