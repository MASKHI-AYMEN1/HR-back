from pydantic import BaseModel, Field, ConfigDict, field_serializer
from typing import Optional
from datetime import datetime, date


class CandidatureDTO(BaseModel):
    id: str
    offer_id: str = Field(..., alias="offerId")
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    phone: Optional[str] = None
    email: Optional[str] = None
    date_naissance: Optional[date] = Field(None, alias="dateNaissance")
    created_at: Optional[datetime] = Field(None, alias="createdAt")
    status: Optional[str] = Field("en_cours", alias="status")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")
    evaluation_rh_date: Optional[datetime] = Field(None, alias="evaluationRhDate")
    evaluation_technique_date: Optional[datetime] = Field(None, alias="evaluationTechniqueDate")
    evaluation_manager_date: Optional[datetime] = Field(None, alias="evaluationManagerDate")

    @field_serializer('date_naissance')
    def serialize_date_naissance(self, value: Optional[date]) -> Optional[str]:
        return value.isoformat() if value else None

    @field_serializer('created_at', 'date_deleted', 'evaluation_rh_date', 'evaluation_technique_date', 'evaluation_manager_date')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class AttachmentDTO(BaseModel):
    id: str
    candidature_id: str = Field(..., alias="candidatureId")
    file_name: str = Field(..., alias="fileName")
    file_url: str = Field(..., alias="fileUrl")
    file_type: str = Field(..., alias="fileType")
    uploaded_at: Optional[datetime] = Field(None, alias="uploadedAt")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('uploaded_at', 'date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
