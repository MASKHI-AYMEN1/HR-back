from pydantic import BaseModel, Field, field_serializer
from typing import Optional, List
from datetime import datetime
from pydantic import ConfigDict

from ..schemas import TypeContrat, OfferStatus


class OfferDTO(BaseModel):
    id: str
    title: str
    date_creation: Optional[datetime] = Field(None, alias="dateCreation")
    date_deadline: Optional[datetime] = Field(None, alias="dateDeadline")
    description: Optional[str] = None
    salary: Optional[float] = None
    niveau: Optional[str] = None
    experience_domain: Optional[str] = Field(None, alias="experienceDomain")
    type_contrat: Optional[List[TypeContrat]] = Field(default_factory=list, alias="typeContrat")
    image: Optional[str] = None
    status: Optional[OfferStatus] = OfferStatus.ouverte
    is_closed: Optional[bool] = Field(False, alias="isClosed")

    # soft delete info
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('date_creation', 'date_deadline', 'date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
