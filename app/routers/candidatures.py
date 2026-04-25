from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from typing import Optional
from sqlalchemy.orm import Session
import os

from .. import schemas
from ..database import get_db
from app.models.user import User
from app.services import auth_service, candidature_service

router = APIRouter(
    prefix="/api/v1/candidatures",
    tags=["candidatures"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")


# ========== CRUD Endpoints ==========

@router.post("/", response_model=schemas.CandidatureResponse)
async def create_candidature(
    offer_id: str = Form(...),
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: Optional[str] = Form(None),
    email: Optional[str] = Form(None),
    date_naissance: Optional[str] = Form(None),
    user_id: Optional[str] = Form(None),
    cv: Optional[UploadFile] = File(None),
    cover_letter: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
):
    """Create a new candidature with attachments."""
    data = await candidature_service.create_candidature(
        db, offer_id, first_name, last_name, phone, email, date_naissance, cv, cover_letter, user_id
    )
    return schemas.CandidatureResponse(data=data)


@router.get("/me", response_model=schemas.MyCandidaturesResponse)
def get_my_candidatures(
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db)
):
    """Get candidatures for the currently authenticated user."""
    return schemas.MyCandidaturesResponse(
        data=candidature_service.get_my_candidatures(
            db=db,
            email=current_user.email,
            user_id=current_user.id
        )
    )


@router.get("/{candidature_id}", response_model=schemas.CandidatureResponse)
def read_candidature(candidature_id: str, db: Session = Depends(get_db)):
    """Get a specific candidature."""
    return schemas.CandidatureResponse(data=candidature_service.get_candidature(db, candidature_id))


@router.put("/{candidature_id}", response_model=schemas.CandidatureResponse, dependencies=[Depends(auth_service.get_current_user)])
def update_candidature(candidature_id: str, c: schemas.CandidatureCreate, db: Session = Depends(get_db)):
    """Update a candidature."""
    return schemas.CandidatureResponse(data=candidature_service.update_candidature(db, candidature_id, c))


@router.delete("/{candidature_id}", response_model=schemas.CandidatureResponse, dependencies=[Depends(auth_service.get_current_user)])
def delete_candidature(candidature_id: str, db: Session = Depends(get_db)):
    """Soft delete a candidature."""
    return schemas.CandidatureResponse(data=candidature_service.delete_candidature(db, candidature_id))


@router.get("/", response_model=schemas.CandidaturesPageResponse, dependencies=[Depends(auth_service.get_current_user)])
def list_candidatures(
    offer_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List candidatures with filters and pagination."""
    candidatures, total = candidature_service.list_candidatures(db, offer_id, skip, limit, search, status)
    page = (skip // limit) + 1
    total_pages = (total + limit - 1) // limit if limit > 0 else 0
    return schemas.CandidaturesPageResponse(
        data=candidatures,
        total=total,
        page=page,
        page_size=limit,
        total_pages=total_pages
    )


@router.patch(
    "/{candidature_id}/status",
    response_model=schemas.CandidatureResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_candidature_status(
    candidature_id: str,
    body: schemas.CandidatureStatusUpdate,
    db: Session = Depends(get_db),
):
    """Update candidature status (DEPRECATED - utilisez /transition pour le nouveau workflow)."""
    return schemas.CandidatureResponse(
        data=candidature_service.update_candidature_status(
            db, candidature_id, body.status, body.send_email
        )
    )


@router.post(
    "/{candidature_id}/transition",
    response_model=schemas.CandidatureResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def transition_candidature_status(
    candidature_id: str,
    body: schemas.CandidatureTransitionRequest,
    db: Session = Depends(get_db),
):
    """
    Execute a state transition for a candidature.
    
    Actions possibles: "accepter" ou "refuser"
    
    Le nouveau statut sera déterminé automatiquement par la state machine
    en fonction du statut actuel et de l'action demandée.
    
    Si interview_date est fourni, il sera affecté à l'enregistrement d'évaluation créé.
    """
    return schemas.CandidatureResponse(
        data=candidature_service.transition_candidature_status(
            db, candidature_id, body.action, body.interview_date, body.send_email
        )
    )


@router.get(
    "/{candidature_id}/available-actions",
    response_model=schemas.CandidatureAvailableActionsResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_available_actions(
    candidature_id: str,
    db: Session = Depends(get_db),
):
    """Get available actions for a candidature based on its current status."""
    from app.services.candidature_state_machine import CandidatureStateMachine
    from app.models.offer import Candidature
    
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    
    if not db_cand:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Candidature not found")
    
    available_actions = candidature_service.get_candidature_available_actions(db, candidature_id)
    
    return schemas.CandidatureAvailableActionsResponse(
        candidature_id=candidature_id,
        current_status=db_cand.status.value,
        available_actions=available_actions,
        is_final_state=CandidatureStateMachine.is_final_state(db_cand.status)
    )


@router.get(
    "/workflow/info",
    response_model=schemas.WorkflowInfoResponse,
)
def get_workflow_info():
    """Get information about the candidature workflow state machine."""
    from app.services.candidature_state_machine import CandidatureStateMachine
    return schemas.WorkflowInfoResponse(**CandidatureStateMachine.get_workflow_info())


# ========== My Candidatures ==========

@router.get(
    "/me",
    response_model=schemas.MyCandidaturesResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_my_candidatures_authenticated(
    current_user: User = Depends(auth_service.get_current_user),
    db: Session = Depends(get_db),
):
    """Get candidatures for the currently logged-in user (matched by email)."""
    return schemas.MyCandidaturesResponse(
        data=candidature_service.get_my_candidatures(db, current_user.email, user_id=current_user.id)
    )


@router.get(
    "/my/candidatures",
    response_model=schemas.MyCandidaturesResponse,
)
def list_my_candidatures(
    email: str,
    db: Session = Depends(get_db),
):
    """List candidatures for a specific email."""
    return schemas.MyCandidaturesResponse(data=candidature_service.get_my_candidatures(db, email))


# ========== Diagnostic Endpoints ==========

@router.get(
    "/diagnostic/offers",
    response_model=schemas.DiagnosticOffersResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_list_offers(db: Session = Depends(get_db)):
    """List offers for diagnostic."""
    return schemas.DiagnosticOffersResponse(data=candidature_service.get_diagnostic_offers(db))


@router.get(
    "/diagnostic/offers/{offer_id}/candidatures",
    response_model=schemas.DiagnosticCandidaturesResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_list_candidatures_for_offer(offer_id: str, db: Session = Depends(get_db)):
    """List candidatures for a specific offer (for diagnostic)."""
    return schemas.DiagnosticCandidaturesResponse(
        data=candidature_service.get_diagnostic_candidatures(db, offer_id)
    )


@router.post(
    "/diagnostic/compare",
    response_model=schemas.DiagnosticCompareResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_compare_candidatures(body: schemas.DiagnosticCompareRequest, db: Session = Depends(get_db)):
    """Compare candidatures based on diagnostic criteria."""
    return candidature_service.compare_candidatures(db, body.offer_id, body.candidature_ids, body.criteria)


@router.post(
    "/diagnostic/compare-llm",
    dependencies=[Depends(auth_service.get_current_user)],
)
def diagnostic_compare_candidatures_llm(body: schemas.DiagnosticCompareRequest, db: Session = Depends(get_db)):
    """Compare candidatures using LLM (AI-powered intelligent analysis)."""
    return candidature_service.compare_candidatures_with_llm(db, body.offer_id, body.candidature_ids, body.criteria)


@router.get(
    "/{candidature_id}/analyze-llm",
    dependencies=[Depends(auth_service.get_current_user)],
)
def analyze_candidature_llm(candidature_id: str, db: Session = Depends(get_db)):
    """Analyze a single candidature using LLM (AI-powered analysis)."""
    return candidature_service.analyze_candidature_with_llm(db, candidature_id)


# ========== Calendar Endpoints ==========

@router.get(
    "/calendar/interviews",
    response_model=schemas.InterviewCalendarResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_interview_calendar_events(db: Session = Depends(get_db)):
    """Get interview calendar events."""
    return schemas.InterviewCalendarResponse(data=candidature_service.get_interview_calendar_events(db))


# ========== Export Endpoints ==========

@router.get("/export", dependencies=[Depends(auth_service.get_current_user)])
def export_candidatures_excel(offer_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Export candidatures to Excel."""
    output = candidature_service.export_candidatures_excel(db, offer_id)
    
    filename = f"candidatures_offer_{offer_id}.xlsx" if offer_id else "candidatures_all.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/export-cv-details", dependencies=[Depends(auth_service.get_current_user)])
def export_cv_details_excel(offer_id: Optional[str] = None, db: Session = Depends(get_db)):
    """Export CV details with diagnostic scores to Excel."""
    output = candidature_service.export_cv_details_excel(db, offer_id)
    
    filename = f"cv_details_offer_{offer_id}.xlsx" if offer_id else "cv_details_all.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ========== Attachment Endpoints ==========

@router.post("/{candidature_id}/attachments", response_model=schemas.AttachmentResponse)
def create_attachment(candidature_id: str, a: schemas.AttachmentCreate, db: Session = Depends(get_db)):
    """Create an attachment for a candidature."""
    return schemas.AttachmentResponse(data=candidature_service.create_attachment(db, candidature_id, a))


@router.get("/{candidature_id}/attachments", response_model=schemas.AttachmentsListResponse)
def list_attachments(candidature_id: str, db: Session = Depends(get_db)):
    """List attachments for a candidature."""
    return schemas.AttachmentsListResponse(data=candidature_service.list_attachments(db, candidature_id))


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: str, db: Session = Depends(get_db)):
    """Download an attachment file."""
    db_att = candidature_service.get_attachment(db, attachment_id)
    
    full_path = os.path.join(UPLOAD_DIR, os.path.basename(db_att.file_url))
    if not os.path.exists(full_path):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="File not found on disk")
    
    return FileResponse(
        path=full_path,
        filename=db_att.file_name,
        media_type="application/octet-stream",
    )


@router.delete("/attachments/{attachment_id}", response_model=schemas.AttachmentResponse, dependencies=[Depends(auth_service.get_current_user)])
def delete_attachment(attachment_id: str, db: Session = Depends(get_db)):
    """Soft delete an attachment."""
    from datetime import datetime
    from app.models.offer import Attachment
    from app.mappers.candidature_mapper import attachment_to_dto
    from fastapi import HTTPException
    
    db_att = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.is_deleted == False
    ).first()
    if not db_att:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    db_att.is_deleted = True
    db_att.date_deleted = datetime.now()
    db.add(db_att)
    db.commit()
    db.refresh(db_att)
    
    return schemas.AttachmentResponse(data=attachment_to_dto(db_att))
