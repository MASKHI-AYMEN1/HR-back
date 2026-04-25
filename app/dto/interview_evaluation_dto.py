"""DTOs for interview evaluations (RH, Technical, Manager)."""

from pydantic import BaseModel, Field, field_serializer, ConfigDict
from typing import Optional
from datetime import datetime
from enum import Enum


class DisponibiliteEnum(str, Enum):
    immediate = "immediate"
    un_mois = "un_mois"
    deux_mois = "deux_mois"
    trois_mois_plus = "trois_mois_plus"


class InterviewDecisionEnum(str, Enum):
    en_attente = "en_attente"
    accepte = "accepte"
    refuse = "refuse"


# ============== Champs communs pour planification d'entretien ==============

class InterviewSchedulingFields(BaseModel):
    """Champs communs pour la planification d'entretien"""
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(60, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    convocation_sent: Optional[bool] = Field(False, alias="convocationSent")
    convocation_sent_at: Optional[datetime] = Field(None, alias="convocationSentAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


# ============== Entretien RH ==============

class InterviewEvaluationRHBase(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(60, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    score_communication: Optional[float] = Field(None, ge=0, le=5, alias="scoreCommunication")
    score_experience: Optional[float] = Field(None, ge=0, le=5, alias="scoreExperience")
    score_formation: Optional[float] = Field(None, ge=0, le=5, alias="scoreFormation")
    score_motivation: Optional[float] = Field(None, ge=0, le=5, alias="scoreMotivation")
    score_comportement: Optional[float] = Field(None, ge=0, le=5, alias="scoreComportement")
    disponibilite: Optional[DisponibiliteEnum] = None
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = InterviewDecisionEnum.en_attente

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationRHCreate(InterviewEvaluationRHBase):
    pass


class InterviewEvaluationRHUpdate(BaseModel):
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(None, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    score_communication: Optional[float] = Field(None, ge=0, le=5, alias="scoreCommunication")
    score_experience: Optional[float] = Field(None, ge=0, le=5, alias="scoreExperience")
    score_formation: Optional[float] = Field(None, ge=0, le=5, alias="scoreFormation")
    score_motivation: Optional[float] = Field(None, ge=0, le=5, alias="scoreMotivation")
    score_comportement: Optional[float] = Field(None, ge=0, le=5, alias="scoreComportement")
    disponibilite: Optional[DisponibiliteEnum] = None
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationRHDTO(InterviewEvaluationRHBase):
    id: str
    evaluator_id: Optional[str] = Field(None, alias="evaluatorId")
    convocation_sent: bool = Field(False, alias="convocationSent")
    convocation_sent_at: Optional[datetime] = Field(None, alias="convocationSentAt")
    date_evaluation: datetime = Field(..., alias="dateEvaluation")
    date_modification: Optional[datetime] = Field(None, alias="dateModification")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    is_closed: bool = Field(False, alias="isClosed")
    
    # Computed score average
    score_global: Optional[float] = Field(None, alias="scoreGlobal")

    @field_serializer('date_evaluation', 'date_modification', 'date_entretien', 'convocation_sent_at')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None


# ============== Entretien Technique ==============

class InterviewEvaluationTechniqueBase(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(60, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    points_forts: Optional[str] = Field(None, alias="pointsForts")
    points_faibles: Optional[str] = Field(None, alias="pointsFaibles")
    score_competence_technique: Optional[float] = Field(None, ge=0, le=5, alias="scoreCompetenceTechnique")
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = InterviewDecisionEnum.en_attente

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationTechniqueCreate(InterviewEvaluationTechniqueBase):
    pass


class InterviewEvaluationTechniqueUpdate(BaseModel):
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(None, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    points_forts: Optional[str] = Field(None, alias="pointsForts")
    points_faibles: Optional[str] = Field(None, alias="pointsFaibles")
    score_competence_technique: Optional[float] = Field(None, ge=0, le=5, alias="scoreCompetenceTechnique")
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationTechniqueDTO(InterviewEvaluationTechniqueBase):
    id: str
    evaluator_id: Optional[str] = Field(None, alias="evaluatorId")
    convocation_sent: bool = Field(False, alias="convocationSent")
    convocation_sent_at: Optional[datetime] = Field(None, alias="convocationSentAt")
    date_evaluation: datetime = Field(..., alias="dateEvaluation")
    date_modification: Optional[datetime] = Field(None, alias="dateModification")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    is_closed: bool = Field(False, alias="isClosed")

    @field_serializer('date_evaluation', 'date_modification', 'date_entretien', 'convocation_sent_at')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None


# ============== Entretien Manager ==============

class InterviewEvaluationManagerBase(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(60, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = InterviewDecisionEnum.en_attente

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationManagerCreate(InterviewEvaluationManagerBase):
    pass


class InterviewEvaluationManagerUpdate(BaseModel):
    # Planification d'entretien
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(None, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    
    # Évaluation
    commentaire: Optional[str] = None
    decision: Optional[InterviewDecisionEnum] = None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class InterviewEvaluationManagerDTO(InterviewEvaluationManagerBase):
    id: str
    evaluator_id: Optional[str] = Field(None, alias="evaluatorId")
    convocation_sent: bool = Field(False, alias="convocationSent")
    convocation_sent_at: Optional[datetime] = Field(None, alias="convocationSentAt")
    date_evaluation: datetime = Field(..., alias="dateEvaluation")
    date_modification: Optional[datetime] = Field(None, alias="dateModification")
    is_deleted: Optional[bool] = Field(False, alias="isDeleted")
    is_closed: bool = Field(False, alias="isClosed")

    @field_serializer('date_evaluation', 'date_modification', 'date_entretien', 'convocation_sent_at')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None


# ============== Response Models ==============

class InterviewEvaluationRHResponse(BaseModel):
    data: InterviewEvaluationRHDTO


class InterviewEvaluationRHListResponse(BaseModel):
    data: list[InterviewEvaluationRHDTO]


class InterviewEvaluationTechniqueResponse(BaseModel):
    data: InterviewEvaluationTechniqueDTO


class InterviewEvaluationTechniqueListResponse(BaseModel):
    data: list[InterviewEvaluationTechniqueDTO]


class InterviewEvaluationManagerResponse(BaseModel):
    data: InterviewEvaluationManagerDTO


class InterviewEvaluationManagerListResponse(BaseModel):
    data: list[InterviewEvaluationManagerDTO]


# ============== Candidature with all evaluations ==============

class CandidatureInterviewInfo(BaseModel):
    candidature_id: str = Field(..., alias="candidatureId")
    candidature_name: str = Field(..., alias="candidatureName")
    candidature_email: Optional[str] = Field(None, alias="candidatureEmail")
    candidature_status: str = Field(..., alias="candidatureStatus")
    offer_id: str = Field(..., alias="offerId")
    offer_title: str = Field(..., alias="offerTitle")
    
    # Evaluations (if any)
    evaluation_rh: Optional[InterviewEvaluationRHDTO] = Field(None, alias="evaluationRH")
    evaluation_technique: Optional[InterviewEvaluationTechniqueDTO] = Field(None, alias="evaluationTechnique")
    evaluation_manager: Optional[InterviewEvaluationManagerDTO] = Field(None, alias="evaluationManager")

    model_config = ConfigDict(
        populate_by_name=True,
    )


class CandidatureInterviewInfoListResponse(BaseModel):
    data: list[CandidatureInterviewInfo]
    total: int
    page: int
    page_size: int = Field(..., alias="pageSize")
    total_pages: int = Field(..., alias="totalPages")

    model_config = ConfigDict(
        populate_by_name=True,
    )


class CandidatureInterviewInfoResponse(BaseModel):
    data: CandidatureInterviewInfo

    model_config = ConfigDict(
        populate_by_name=True,
    )


# ============== Calendar Interview DTO ==============

class CalendarInterview(BaseModel):
    """DTO pour afficher un entretien dans le calendrier"""
    id: str
    candidature_id: str = Field(..., alias="candidatureId")
    candidature_name: str = Field(..., alias="candidatureName")
    candidature_email: Optional[str] = Field(None, alias="candidatureEmail")
    offer_id: str = Field(..., alias="offerId")
    offer_title: str = Field(..., alias="offerTitle")
    interview_type: str = Field(..., alias="interviewType")  # rh, technique, manager
    
    # Planification
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(60, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")
    convocation_sent: bool = Field(False, alias="convocationSent")
    convocation_sent_at: Optional[datetime] = Field(None, alias="convocationSentAt")
    
    # Status
    decision: str
    date_evaluation: datetime = Field(..., alias="dateEvaluation")
    
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
    
    @field_serializer('date_entretien', 'convocation_sent_at', 'date_evaluation')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None


class CalendarInterviewListResponse(BaseModel):
    data: list[CalendarInterview]
    total: int

    model_config = ConfigDict(
        populate_by_name=True,
    )


class UpdateInterviewScheduling(BaseModel):
    """DTO pour mettre à jour uniquement les informations de planification d'entretien"""
    date_entretien: Optional[datetime] = Field(None, alias="dateEntretien")
    duree_minutes: Optional[int] = Field(None, alias="dureeMinutes")
    lieu: Optional[str] = None
    meet_link: Optional[str] = Field(None, alias="meetLink")
    interviewer_email: Optional[str] = Field(None, alias="interviewerEmail")
    notes_entretien: Optional[str] = Field(None, alias="notesEntretien")

    @field_serializer('date_entretien')
    def serialize_datetime(self, value: Optional[datetime]) -> Optional[str]:
        return value.isoformat() if value else None

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )
