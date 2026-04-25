from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator, field_serializer
from typing import Optional, List
from datetime import datetime, date


class UserBase(BaseModel):
    first_name: Optional[str] = Field(None, alias="firstName")
    last_name: Optional[str] = Field(None, alias="lastName")
    email: EmailStr
    login: str
    photo: Optional[str] = None
    profile_id: Optional[str] = Field(None, alias="profileId")
    profile_name: Optional[str] = Field(None, alias="profileName")

    # soft delete information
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


class UserCreate(UserBase):
    password: str
    roles: Optional[List[str]] = ["User"]


class UserUpdate(UserBase):
    password: Optional[str] = None
    roles: Optional[List[str]] = None


class LoginRequest(BaseModel):
    email: Optional[str] = None
    login: Optional[str] = None
    password: str
    remember_me: Optional[bool] = Field(False, alias="rememberMe")

    @field_validator('email', 'login', mode='before')
    @classmethod
    def at_least_one(cls, v):
        # this is checked in the endpoint
        return v


class UserDTO(UserBase):
    id: str
    roles: List[str] = []

class UserResponse(BaseModel):
    data: UserDTO


class UsersListResponse(BaseModel):
    data: list[UserDTO]


# --- offers schemas ----------------------------------

from enum import Enum


class TypeContrat(str, Enum):
    CDI = "CDI"
    CDD = "CDD"
    CIVP = "CIVP"


class OfferStatus(str, Enum):
    ouverte = "ouverte"
    en_evaluation = "en_evaluation"
    cloturee = "cloturee"


class OfferBase(BaseModel):
    title: str
    # date_creation: Optional[datetime] = Field(None, alias="dateCreation")
    date_deadline: Optional[datetime] = Field(None, alias="dateDeadline")
    description: Optional[str] = Field(None, max_length=10000)
    salary: Optional[float] = None
    niveau: Optional[str] = None
    experience_domain: Optional[str] = Field(None, alias="experienceDomain")
    type_contrat: Optional[List[TypeContrat]] = Field(default_factory=list, alias="typeContrat")
    image: Optional[str] = None  # Base64 encoded image
    status: Optional[OfferStatus] = OfferStatus.ouverte
    is_closed: Optional[bool] = Field(False, alias="isClosed")

    # soft delete info
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('date_deadline', 'date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class OfferCreate(OfferBase):
    # creation date will be set by server if not provided
    pass


class OfferUpdate(OfferBase):
    title: Optional[str] = None


class OfferDTO(OfferBase):
    id: str


class OfferResponse(BaseModel):
    data: OfferDTO


class OffersListResponse(BaseModel):
    data: list[OfferDTO]


class OffersPageResponse(BaseModel):
    data: list[OfferDTO]
    total: int
    page: int
    page_size: int
    total_pages: int


class OfferStatusUpdate(BaseModel):
    status: OfferStatus


# --- candidature schemas ----------------------------------

class AttachmentBase(BaseModel):
    candidature_id: Optional[str] = Field(None, alias="candidatureId")
    file_name: str = Field(..., alias="fileName")
    file_url: str = Field(..., alias="fileUrl")
    file_type: str = Field(..., alias="fileType")  # cv or lettre

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class AttachmentCreate(AttachmentBase):
    pass


class AttachmentDTO(AttachmentBase):
    id: str
    uploaded_at: Optional[datetime] = Field(None, alias="uploadedAt")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('uploaded_at', 'date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None


class AttachmentResponse(BaseModel):
    data: AttachmentDTO


class AttachmentsListResponse(BaseModel):
    data: list[AttachmentDTO]


class CandidatureBase(BaseModel):
    offer_id: str = Field(..., alias="offerId")
    first_name: str = Field(..., alias="firstName")
    last_name: str = Field(..., alias="lastName")
    phone: Optional[str] = None
    email: Optional[str] = None
    date_naissance: Optional[date] = Field(None, alias="dateNaissance")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class CandidatureCreate(CandidatureBase):
    pass


class CandidatureDTO(CandidatureBase):
    id: str
    created_at: Optional[datetime] = Field(None, alias="createdAt")
    status: Optional[str] = Field("en_cours", alias="status")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    date_deleted: Optional[datetime] = Field(None, alias="dateDeleted")
    deleted_by: Optional[str] = Field(None, alias="deletedBy")

    @field_serializer('created_at', 'date_deleted')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    @field_serializer('date_naissance')
    def serialize_date(self, value: Optional[date]) -> Optional[str]:
        return value.isoformat() if value else None


class CandidatureStatusUpdate(BaseModel):
    status: str  # accepter | refuser | entretien | en_attente (anciens statuts - DEPRECATED)
    send_email: bool = Field(False, alias="sendEmail")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class CandidatureTransitionRequest(BaseModel):
    """Request pour effectuer une transition de statut via la state machine."""
    action: str  # "accepter" ou "refuser"
    interview_date: Optional[datetime] = Field(None, alias="interviewDate")
    send_email: bool = Field(False, alias="sendEmail")

    @field_serializer('interview_date')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class CandidatureAvailableActionsResponse(BaseModel):
    """Response contenant les actions disponibles pour une candidature."""
    candidature_id: str = Field(..., alias="candidatureId")
    current_status: str = Field(..., alias="currentStatus")
    available_actions: List[str] = Field(..., alias="availableActions")
    is_final_state: bool = Field(..., alias="isFinalState")

    model_config = ConfigDict(
        populate_by_name=True,
    )


class WorkflowInfoResponse(BaseModel):
    """Response contenant les informations du workflow de candidature."""
    workflow: dict

    model_config = ConfigDict(
        populate_by_name=True,
    )


class CandidatureResponse(BaseModel):
    data: CandidatureDTO


class CandidaturesListResponse(BaseModel):
    data: list[CandidatureDTO]


class CandidaturesPageResponse(BaseModel):
    data: list[CandidatureDTO]
    total: int
    page: int
    page_size: int
    total_pages: int


class MyCandidatureItem(BaseModel):
    id: str
    offer_id: str = Field(..., alias="offerId")
    offer_title: str = Field(..., alias="offerTitle")
    status: Optional[str] = None
    created_at: Optional[datetime] = Field(None, alias="createdAt")
    evaluation_rh_date: Optional[datetime] = Field(None, alias="evaluationRhDate")
    evaluation_technique_date: Optional[datetime] = Field(None, alias="evaluationTechniqueDate")
    evaluation_manager_date: Optional[datetime] = Field(None, alias="evaluationManagerDate")

    @field_serializer('created_at', 'evaluation_rh_date', 'evaluation_technique_date', 'evaluation_manager_date')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        populate_by_name=True,
    )


class MyCandidaturesResponse(BaseModel):
    data: list[MyCandidatureItem]


class DiagnosticOfferItem(BaseModel):
    id: str
    title: str


class DiagnosticOffersResponse(BaseModel):
    data: list[DiagnosticOfferItem]


class DiagnosticCandidatureItem(BaseModel):
    id: str
    full_name: str = Field(..., alias="fullName")
    email: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[datetime] = Field(None, alias="createdAt")

    @field_serializer('created_at')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        populate_by_name=True,
    )


class DiagnosticCandidaturesResponse(BaseModel):
    data: list[DiagnosticCandidatureItem]


class DiagnosticCompareRequest(BaseModel):
    offer_id: str = Field(..., alias="offerId")
    candidature_ids: list[str] = Field(..., alias="candidatureIds")
    criteria: list[str] = Field(default_factory=list)

    model_config = ConfigDict(
        populate_by_name=True,
    )


class DiagnosticCompareRow(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    full_name: str = Field(..., alias="fullName")
    email: Optional[str] = None
    score_offer: float = Field(0.0, alias="scoreOffer")
    score_profile: float = Field(0.0, alias="scoreProfile")
    score_skills: float = Field(0.0, alias="scoreSkills")
    score_formation: float = Field(0.0, alias="scoreFormation")
    score_experience: float = Field(0.0, alias="scoreExperience")
    score_languages: float = Field(0.0, alias="scoreLanguages")
    score_certifications: float = Field(0.0, alias="scoreCertifications")
    total_score: float = Field(0.0, alias="totalScore")
    criteria_details: list[dict] = Field(default_factory=list, alias="criteriaDetails")

    model_config = ConfigDict(
        populate_by_name=True,
    )


class DiagnosticCompareResponse(BaseModel):
    offer_id: str = Field(..., alias="offerId")
    offer_title: str = Field(..., alias="offerTitle")
    criteria: list[str]
    results: list[DiagnosticCompareRow]

    model_config = ConfigDict(
        populate_by_name=True,
    )


class InterviewCalendarEvent(BaseModel):
    id: str
    candidature_id: str = Field(..., alias="candidatureId")
    offer_id: str = Field(..., alias="offerId")
    offer_title: str = Field(..., alias="offerTitle")
    candidate_name: str = Field(..., alias="candidateName")
    candidate_email: Optional[str] = Field(None, alias="candidateEmail")
    start: datetime
    end: datetime
    status: str

    @field_serializer('start', 'end')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        populate_by_name=True,
    )


class InterviewCalendarResponse(BaseModel):
    data: list[InterviewCalendarEvent]


# --- Evaluation schemas ----------------------------------

class EvaluationBase(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    score_competences_techniques: Optional[float] = Field(None, ge=0, le=5, alias="scoreCompetencesTechniques")
    score_soft_skills: Optional[float] = Field(None, ge=0, le=5, alias="scoreSoftSkills")
    score_experience: Optional[float] = Field(None, ge=0, le=5, alias="scoreExperience")
    score_formation: Optional[float] = Field(None, ge=0, le=5, alias="scoreFormation")
    score_motivation: Optional[float] = Field(None, ge=0, le=5, alias="scoreMotivation")
    score_adequation_poste: Optional[float] = Field(None, ge=0, le=5, alias="scoreAdequationPoste")
    commentaires: Optional[str] = None
    points_forts: Optional[str] = Field(None, alias="pointsForts")
    points_faibles: Optional[str] = Field(None, alias="pointsFaibles")
    recommandation: Optional[str] = None  # "accepter", "refuser", "entretien", "en_attente"

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class EvaluationCreate(EvaluationBase):
    pass


class EvaluationUpdate(BaseModel):
    score_competences_techniques: Optional[float] = Field(None, ge=0, le=5, alias="scoreCompetencesTechniques")
    score_soft_skills: Optional[float] = Field(None, ge=0, le=5, alias="scoreSoftSkills")
    score_experience: Optional[float] = Field(None, ge=0, le=5, alias="scoreExperience")
    score_formation: Optional[float] = Field(None, ge=0, le=5, alias="scoreFormation")
    score_motivation: Optional[float] = Field(None, ge=0, le=5, alias="scoreMotivation")
    score_adequation_poste: Optional[float] = Field(None, ge=0, le=5, alias="scoreAdequationPoste")
    commentaires: Optional[str] = None
    points_forts: Optional[str] = Field(None, alias="pointsForts")
    points_faibles: Optional[str] = Field(None, alias="pointsFaibles")
    recommandation: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class EvaluationDTO(EvaluationBase):
    id: str
    evaluator_id: str = Field(..., alias="evaluatorId")
    score_global: Optional[float] = Field(None, alias="scoreGlobal")
    date_evaluation: datetime = Field(..., alias="dateEvaluation")
    date_modification: Optional[datetime] = Field(None, alias="dateModification")

    @field_serializer('date_evaluation', 'date_modification')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class EvaluationResponse(BaseModel):
    data: EvaluationDTO


class EvaluationsListResponse(BaseModel):
    data: list[EvaluationDTO]
