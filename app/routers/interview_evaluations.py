"""API routes for interview evaluations (RH, Technical, Manager)."""

from fastapi import APIRouter, Depends, Query
from typing import Optional
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.user import User
from app.models.offer import Candidature, Offer
from app.services import auth_service
from app.services import interview_evaluation_service as svc
from app.services.llm_service import (
    generate_rh_interview_questions,
    generate_technical_interview_questions,
    generate_manager_interview_questions
)
from app.services.offer_service import get_offer
from app.utils.cv_parser import extract_text_from_pdf
from fastapi import HTTPException, status
from app.dto.interview_evaluation_dto import (
    InterviewEvaluationRHCreate,
    InterviewEvaluationRHUpdate,
    InterviewEvaluationRHResponse,
    InterviewEvaluationRHListResponse,
    InterviewEvaluationTechniqueCreate,
    InterviewEvaluationTechniqueUpdate,
    InterviewEvaluationTechniqueResponse,
    InterviewEvaluationTechniqueListResponse,
    InterviewEvaluationManagerCreate,
    InterviewEvaluationManagerUpdate,
    InterviewEvaluationManagerResponse,
    InterviewEvaluationManagerListResponse,
    CandidatureInterviewInfoListResponse,
    CandidatureInterviewInfoResponse,
    CalendarInterviewListResponse,
    CalendarInterview,
    UpdateInterviewScheduling,
)

router = APIRouter(
    prefix="/api/v1/interview-evaluations",
    tags=["interview-evaluations"],
)


# =====================================================
# Candidatures lists for each interview type
# =====================================================

@router.get(
    "/rh/candidatures",
    response_model=CandidatureInterviewInfoListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_candidatures_for_rh(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    is_closed: Optional[bool] = Query(None),
    offer_name: Optional[str] = Query(None),
    candidate_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List candidatures eligible for RH interview (status: evaluation_rh)."""
    results, total, p, ps, tp = svc.list_candidatures_for_interview_type(
        db, "rh", page, page_size, search, is_closed, offer_name, candidate_name
    )
    return CandidatureInterviewInfoListResponse(
        data=results, total=total, page=p, page_size=ps, total_pages=tp
    )


@router.get(
    "/technique/candidatures",
    response_model=CandidatureInterviewInfoListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_candidatures_for_technique(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    is_closed: Optional[bool] = Query(None),
    offer_name: Optional[str] = Query(None),
    candidate_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List candidatures eligible for Technical interview (status: evaluation_technique)."""
    results, total, p, ps, tp = svc.list_candidatures_for_interview_type(
        db, "technique", page, page_size, search, is_closed, offer_name, candidate_name
    )
    return CandidatureInterviewInfoListResponse(
        data=results, total=total, page=p, page_size=ps, total_pages=tp
    )


@router.get(
    "/manager/candidatures",
    response_model=CandidatureInterviewInfoListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_candidatures_for_manager(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = Query(None),
    is_closed: Optional[bool] = Query(None),
    offer_name: Optional[str] = Query(None),
    candidate_name: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List candidatures eligible for Manager interview (status: evaluation_manager)."""
    results, total, p, ps, tp = svc.list_candidatures_for_interview_type(
        db, "manager", page, page_size, search, is_closed, offer_name, candidate_name
    )
    return CandidatureInterviewInfoListResponse(
        data=results, total=total, page=p, page_size=ps, total_pages=tp
    )


@router.get(
    "/candidature/{candidature_id}",
    response_model=CandidatureInterviewInfoResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_candidature_info(
    candidature_id: str,
    db: Session = Depends(get_db),
):
    """Get complete information for a specific candidature including all evaluations."""
    result = svc.get_candidature_info(db, candidature_id)
    return CandidatureInterviewInfoResponse(data=result)


# =====================================================
# Entretien RH endpoints
# =====================================================

@router.post(
    "/rh",
    response_model=InterviewEvaluationRHResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def create_evaluation_rh(
    data: InterviewEvaluationRHCreate,
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new RH interview evaluation."""
    result = svc.create_evaluation_rh(db, data, current_user.id)
    return InterviewEvaluationRHResponse(data=result)


@router.put(
    "/rh/{evaluation_id}",
    response_model=InterviewEvaluationRHResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_evaluation_rh(
    evaluation_id: str,
    data: InterviewEvaluationRHUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing RH interview evaluation."""
    result = svc.update_evaluation_rh(db, evaluation_id, data)
    return InterviewEvaluationRHResponse(data=result)


@router.get(
    "/rh/{evaluation_id}",
    response_model=InterviewEvaluationRHResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_rh(
    evaluation_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific RH evaluation by ID."""
    result = svc.get_evaluation_rh(db, evaluation_id)
    return InterviewEvaluationRHResponse(data=result)


@router.get(
    "/rh/by-candidature/{candidature_id}",
    response_model=InterviewEvaluationRHResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_rh_by_candidature(
    candidature_id: str,
    db: Session = Depends(get_db),
):
    """Get RH evaluation for a specific candidature."""
    result = svc.get_evaluation_rh_by_candidature(db, candidature_id)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="RH evaluation not found for this candidature")
    return InterviewEvaluationRHResponse(data=result)


@router.get(
    "/rh",
    response_model=InterviewEvaluationRHListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_evaluations_rh(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all RH evaluations."""
    results = svc.list_evaluations_rh(db, skip, limit)
    return InterviewEvaluationRHListResponse(data=results)


# =====================================================
# Entretien Technique endpoints
# =====================================================

@router.post(
    "/technique",
    response_model=InterviewEvaluationTechniqueResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def create_evaluation_technique(
    data: InterviewEvaluationTechniqueCreate,
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new Technical interview evaluation."""
    result = svc.create_evaluation_technique(db, data, current_user.id)
    return InterviewEvaluationTechniqueResponse(data=result)


@router.put(
    "/technique/{evaluation_id}",
    response_model=InterviewEvaluationTechniqueResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_evaluation_technique(
    evaluation_id: str,
    data: InterviewEvaluationTechniqueUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing Technical interview evaluation."""
    result = svc.update_evaluation_technique(db, evaluation_id, data)
    return InterviewEvaluationTechniqueResponse(data=result)


@router.get(
    "/technique/{evaluation_id}",
    response_model=InterviewEvaluationTechniqueResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_technique(
    evaluation_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific Technical evaluation by ID."""
    result = svc.get_evaluation_technique(db, evaluation_id)
    return InterviewEvaluationTechniqueResponse(data=result)


@router.get(
    "/technique/by-candidature/{candidature_id}",
    response_model=InterviewEvaluationTechniqueResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_technique_by_candidature(
    candidature_id: str,
    db: Session = Depends(get_db),
):
    """Get Technical evaluation for a specific candidature."""
    result = svc.get_evaluation_technique_by_candidature(db, candidature_id)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Technical evaluation not found for this candidature")
    return InterviewEvaluationTechniqueResponse(data=result)


@router.get(
    "/technique",
    response_model=InterviewEvaluationTechniqueListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_evaluations_technique(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all Technical evaluations."""
    results = svc.list_evaluations_technique(db, skip, limit)
    return InterviewEvaluationTechniqueListResponse(data=results)


# =====================================================
# Entretien Manager endpoints
# =====================================================

@router.post(
    "/manager",
    response_model=InterviewEvaluationManagerResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def create_evaluation_manager(
    data: InterviewEvaluationManagerCreate,
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a new Manager interview evaluation."""
    result = svc.create_evaluation_manager(db, data, current_user.id)
    return InterviewEvaluationManagerResponse(data=result)


@router.put(
    "/manager/{evaluation_id}",
    response_model=InterviewEvaluationManagerResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_evaluation_manager(
    evaluation_id: str,
    data: InterviewEvaluationManagerUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing Manager interview evaluation."""
    result = svc.update_evaluation_manager(db, evaluation_id, data)
    return InterviewEvaluationManagerResponse(data=result)


@router.get(
    "/manager/{evaluation_id}",
    response_model=InterviewEvaluationManagerResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_manager(
    evaluation_id: str,
    db: Session = Depends(get_db),
):
    """Get a specific Manager evaluation by ID."""
    result = svc.get_evaluation_manager(db, evaluation_id)
    return InterviewEvaluationManagerResponse(data=result)


@router.get(
    "/manager/by-candidature/{candidature_id}",
    response_model=InterviewEvaluationManagerResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_manager_by_candidature(
    candidature_id: str,
    db: Session = Depends(get_db),
):
    """Get Manager evaluation for a specific candidature."""
    result = svc.get_evaluation_manager_by_candidature(db, candidature_id)
    if not result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Manager evaluation not found for this candidature")
    return InterviewEvaluationManagerResponse(data=result)


@router.get(
    "/manager",
    response_model=InterviewEvaluationManagerListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_evaluations_manager(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    """List all Manager evaluations."""
    results = svc.list_evaluations_manager(db, skip, limit)
    return InterviewEvaluationManagerListResponse(data=results)


# =====================================================
# Calendar endpoint
# =====================================================

@router.get(
    "/calendar",
    response_model=CalendarInterviewListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_calendar_interviews(
    interview_type: Optional[str] = Query(None, pattern="^(rh|technique|manager)$"),
    db: Session = Depends(get_db),
):
    """Get all scheduled interviews for calendar display from all evaluation tables."""
    interviews = svc.get_all_interviews_for_calendar(db, interview_type)
    return CalendarInterviewListResponse(data=interviews, total=len(interviews))


@router.put(
    "/calendar/{evaluation_id}/scheduling",
    response_model=BaseModel,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_calendar_interview_scheduling(
    evaluation_id: str,
    interview_type: str = Query(..., pattern="^(rh|technique|manager)$"),
    data: UpdateInterviewScheduling = None,
    db: Session = Depends(get_db),
):
    """Update interview scheduling information from calendar view."""
    result = svc.update_interview_scheduling(
        db, 
        evaluation_id, 
        interview_type, 
        data.model_dump(exclude_unset=True)
    )
    return {"success": True, "data": result}


# =====================================================
# Question Generation Endpoints
# =====================================================

class InterviewQuestionsRequest(BaseModel):
    offer_id: str
    candidature_id: Optional[str] = None
    num_questions: int = 10


class InterviewQuestion(BaseModel):
    id: int
    category: str
    question: str
    follow_up: Optional[str] = None
    evaluation_tips: Optional[str] = None
    expected_concepts: Optional[list[str]] = None


class InterviewQuestionsResponse(BaseModel):
    questions: list[InterviewQuestion] = []
    interview_structure: Optional[str] = None
    key_technical_areas: Optional[list[str]] = None
    key_rh_areas: Optional[list[str]] = None
    key_managerial_areas: Optional[list[str]] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    offer_title: Optional[str] = None
    interview_type: Optional[str] = None
    error: Optional[str] = None
    raw_response: Optional[str] = None
    note: Optional[str] = None
    
    class Config:
        extra = "allow"  # Allow additional fields from the LLM response


@router.post("/generate/rh", response_model=InterviewQuestionsResponse)
def generate_rh_questions_endpoint(
    request: InterviewQuestionsRequest,
    db: Session = Depends(get_db),
):
    """Generate RH interview questions for an offer, optionally tailored to a specific candidate"""
    
    offer = get_offer(db, request.offer_id)
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    candidate_name = None
    cv_content = None
    
    if request.candidature_id:
        candidature = db.query(Candidature).filter(
            Candidature.id == request.candidature_id,
            Candidature.is_deleted == False
        ).first()
        
        if not candidature:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidature not found"
            )
        
        if candidature.offer_id != request.offer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Candidature does not belong to this offer"
            )
        
        candidate_name = f"{candidature.first_name} {candidature.last_name}"
        
        cv_attachment = next((a for a in candidature.attachments if a.file_type == 'cv' and not a.is_deleted), None)
        if cv_attachment:
            try:
                cv_content = extract_text_from_pdf(cv_attachment.file_url)
            except Exception as e:
                cv_content = f"Candidat: {candidate_name}\nEmail: {candidature.email}"
    
    result = generate_rh_interview_questions(
        offer_title=offer.title,
        offer_description=offer.description,
        candidate_name=candidate_name,
        cv_content=cv_content,
        num_questions=request.num_questions
    )
    
    return result


@router.post("/generate/technique", response_model=InterviewQuestionsResponse)
def generate_technique_questions_endpoint(
    request: InterviewQuestionsRequest,
    db: Session = Depends(get_db),
):
    """Generate technical interview questions for an offer, optionally tailored to a specific candidate"""
    
    offer = get_offer(db, request.offer_id)
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    candidate_name = None
    cv_content = None
    
    if request.candidature_id:
        candidature = db.query(Candidature).filter(
            Candidature.id == request.candidature_id,
            Candidature.is_deleted == False
        ).first()
        
        if not candidature:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidature not found"
            )
        
        if candidature.offer_id != request.offer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Candidature does not belong to this offer"
            )
        
        candidate_name = f"{candidature.first_name} {candidature.last_name}"
        
        cv_attachment = next((a for a in candidature.attachments if a.file_type == 'cv' and not a.is_deleted), None)
        if cv_attachment:
            try:
                cv_content = extract_text_from_pdf(cv_attachment.file_url)
            except Exception as e:
                cv_content = f"Candidat: {candidate_name}\nEmail: {candidature.email}"
    
    result = generate_technical_interview_questions(
        offer_title=offer.title,
        offer_description=offer.description,
        candidate_name=candidate_name,
        cv_content=cv_content,
        num_questions=request.num_questions
    )
    
    return result


@router.post("/generate/manager", response_model=InterviewQuestionsResponse)
def generate_manager_questions_endpoint(
    request: InterviewQuestionsRequest,
    db: Session = Depends(get_db),
):
    """Generate manager interview questions for an offer, optionally tailored to a specific candidate"""
    
    offer = get_offer(db, request.offer_id)
    
    if not offer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Offer not found"
        )
    
    candidate_name = None
    cv_content = None
    
    if request.candidature_id:
        candidature = db.query(Candidature).filter(
            Candidature.id == request.candidature_id,
            Candidature.is_deleted == False
        ).first()
        
        if not candidature:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Candidature not found"
            )
        
        if candidature.offer_id != request.offer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Candidature does not belong to this offer"
            )
        
        candidate_name = f"{candidature.first_name} {candidature.last_name}"
        
        cv_attachment = next((a for a in candidature.attachments if a.file_type == 'cv' and not a.is_deleted), None)
        if cv_attachment:
            try:
                cv_content = extract_text_from_pdf(cv_attachment.file_url)
            except Exception as e:
                cv_content = f"Candidat: {candidate_name}\nEmail: {candidature.email}"
    
    result = generate_manager_interview_questions(
        offer_title=offer.title,
        offer_description=offer.description,
        candidate_name=candidate_name,
        cv_content=cv_content,
        num_questions=request.num_questions
    )
    
    return result

