from app.dto.candidature_dto import CandidatureDTO, AttachmentDTO
from app.models.offer import Candidature, Attachment
from typing import Optional
from datetime import datetime


def candidature_to_dto(
    c: Candidature,
    evaluation_rh_date: Optional[datetime] = None,
    evaluation_technique_date: Optional[datetime] = None,
    evaluation_manager_date: Optional[datetime] = None,
) -> CandidatureDTO:
    return CandidatureDTO(
        id=c.id,
        offer_id=c.offer_id,
        first_name=c.first_name,
        last_name=c.last_name,
        phone=c.phone,
        email=c.email,
        date_naissance=c.date_naissance,
        created_at=c.created_at,
        status=c.status.value if c.status else "en_cours",
        is_deleted=c.is_deleted,
        date_deleted=c.date_deleted,
        deleted_by=c.deleted_by,
        evaluation_rh_date=evaluation_rh_date,
        evaluation_technique_date=evaluation_technique_date,
        evaluation_manager_date=evaluation_manager_date,
    )


def attachment_to_dto(a: Attachment) -> AttachmentDTO:
    return AttachmentDTO(
        id=a.id,
        candidature_id=a.candidature_id,
        file_name=a.file_name,
        file_url=a.file_url,
        file_type=a.file_type,
        uploaded_at=a.uploaded_at,
        is_deleted=a.is_deleted,
        date_deleted=a.date_deleted,
        deleted_by=a.deleted_by,
    )
