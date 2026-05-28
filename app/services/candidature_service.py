"""Service layer for candidature-related business logic."""

from typing import Optional, List, Dict, Tuple
from datetime import datetime, date, timedelta
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
import uuid
import os
import re
import json
import io
import logging
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

from app.models.offer import Offer, Candidature, Attachment, CandidatureStatusEnum
from app.models.interview_evaluation import (
    InterviewEvaluationRH,
    InterviewEvaluationTechnique,
    InterviewEvaluationManager
)
from app.mappers.candidature_mapper import candidature_to_dto, attachment_to_dto
from app.dto.candidature_dto import CandidatureDTO, AttachmentDTO
from app import schemas
from app.utils.cv_parser import parse_cv
from app.utils.email_service import (
    send_decision_email, 
    send_application_confirmation_email,
    send_evaluation_rh_email,
    send_evaluation_technique_email,
    send_evaluation_manager_email,
    send_hired_email,
    send_rejection_email
)
from app.services.candidature_state_machine import CandidatureStateMachine


logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/png",
    "image/jpeg",
}
MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB

DIAGNOSTIC_DEFAULT_CRITERIA = ["offer", "profile", "skills", "formation", "experience"]


# ========== Helper Functions ==========

def normalize_text(text: str) -> str:
    """Normalize text by removing special characters and extra spaces."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-zA-Z0-9\s]", " ", (text or "").lower())).strip()


def to_tokens(text: str) -> set[str]:
    """Convert text to set of tokens (words longer than 2 characters)."""
    normalized = normalize_text(text)
    return {token for token in normalized.split(" ") if len(token) > 2}


def score_text_match(reference: str, candidate: str) -> float:
    """Calculate matching score between reference text and candidate text."""
    ref_tokens = to_tokens(reference)
    cand_tokens = to_tokens(candidate)
    if not ref_tokens or not cand_tokens:
        return 0.0
    overlap = len(ref_tokens.intersection(cand_tokens))
    return round((overlap / len(ref_tokens)) * 100, 2)


def parse_offer_contracts(raw_value) -> list[str]:
    """Parse contract types from various formats."""
    if raw_value is None:
        return []
    if isinstance(raw_value, list):
        return [str(v) for v in raw_value if v]
    if isinstance(raw_value, str):
        stripped = raw_value.strip()
        if not stripped:
            return []
        if stripped.startswith("["):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    return [str(v) for v in parsed if v]
            except Exception:
                pass
        return [stripped]
    return [str(raw_value)]


def build_offer_reference_text(offer: Offer) -> str:
    """Build reference text from offer details."""
    contracts = " ".join(parse_offer_contracts(getattr(offer, "type_contrat", None)))
    return " ".join(
        [
            offer.title or "",
            offer.description or "",
            offer.experience_domain or "",
            offer.niveau or "",
            contracts,
        ]
    )


def compute_diagnostic_scores(
    criteria: list[str],
    offer_reference_text: str,
    sections: dict[str, str],
) -> tuple[dict[str, float], dict[str, str], dict[str, float]]:
    """Compute diagnostic scores for candidature."""
    profile_text = sections.get("profile", "")
    skills_text = sections.get("skills", "")
    formation_text = sections.get("education", "")
    experience_text = sections.get("experiences", "")
    languages_text = sections.get("languages", "")
    certifications_text = sections.get("certifications", "")
    projects_text = sections.get("projects", "")
    full_cv_text = " ".join(
        [
            profile_text,
            skills_text,
            formation_text,
            experience_text,
            languages_text,
            certifications_text,
            projects_text,
        ]
    )

    criterion_score_map = {
        "offer": score_text_match(offer_reference_text, full_cv_text),
        "profile": score_text_match(offer_reference_text, profile_text),
        "skills": score_text_match(offer_reference_text, skills_text),
        "formation": score_text_match(offer_reference_text, formation_text),
        "education": score_text_match(offer_reference_text, formation_text),
        "experience": score_text_match(offer_reference_text, experience_text),
        "experiences": score_text_match(offer_reference_text, experience_text),
        "languages": score_text_match(offer_reference_text, languages_text),
        "certifications": score_text_match(offer_reference_text, certifications_text),
        "projects": score_text_match(offer_reference_text, projects_text),
    }

    criterion_content_map = {
        "offer": full_cv_text,
        "profile": profile_text,
        "skills": skills_text,
        "formation": formation_text,
        "education": formation_text,
        "experience": experience_text,
        "experiences": experience_text,
        "languages": languages_text,
        "certifications": certifications_text,
        "projects": projects_text,
    }

    selected = criteria or DIAGNOSTIC_DEFAULT_CRITERIA
    selected_scores = [criterion_score_map.get(criterion, 0.0) for criterion in selected]
    total_score = round(sum(selected_scores) / max(len(selected_scores), 1), 2)

    score_summary = {
        "score_offer": criterion_score_map.get("offer", 0.0),
        "score_profile": criterion_score_map.get("profile", 0.0),
        "score_skills": criterion_score_map.get("skills", 0.0),
        "score_formation": criterion_score_map.get("formation", criterion_score_map.get("education", 0.0)),
        "score_experience": criterion_score_map.get("experience", criterion_score_map.get("experiences", 0.0)),
        "score_languages": criterion_score_map.get("languages", 0.0),
        "score_certifications": criterion_score_map.get("certifications", 0.0),
        "total_score": total_score,
    }

    return score_summary, criterion_content_map, criterion_score_map


async def save_file(upload: UploadFile, label: str) -> tuple[str, str]:
    """Save an UploadFile to disk and return (file_url, file_name)."""
    if upload.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"{label}: type de fichier '{upload.content_type}' non autorisé.",
        )
    contents = await upload.read()
    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(status_code=400, detail=f"{label}: fichier trop volumineux (max 10 Mo).")
    ext = os.path.splitext(upload.filename or "file")[1] or ".bin"
    unique_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(UPLOAD_DIR, unique_name)
    with open(dest, "wb") as f:
        f.write(contents)
    return f"/uploads/{unique_name}", upload.filename or unique_name


# ========== Service Functions ==========

async def create_candidature(
    db: Session,
    offer_id: str,
    first_name: str,
    last_name: str,
    phone: Optional[str] = None,
    email: Optional[str] = None,
    date_naissance: Optional[str] = None,
    cv: Optional[UploadFile] = None,
    cover_letter: Optional[UploadFile] = None,
    user_id: Optional[str] = None,
) -> CandidatureDTO:
    """Create a new candidature with attachments."""
    new = Candidature(
        offer_id=offer_id,
        first_name=first_name,
        last_name=last_name,
        phone=phone,
        email=email,
        date_naissance=datetime.strptime(date_naissance, "%Y-%m-%d").date() if date_naissance else None,
        user_id=user_id if user_id else None,
    )
    db.add(new)
    db.flush()

    # Save CV attachment
    if cv and cv.filename:
        file_url, file_name = await save_file(cv, "CV")
        db.add(Attachment(
            candidature_id=new.id,
            file_name=file_name,
            file_url=file_url,
            file_type="cv",
        ))

    # Save cover letter attachment
    if cover_letter and cover_letter.filename:
        file_url, file_name = await save_file(cover_letter, "Lettre de motivation")
        db.add(Attachment(
            candidature_id=new.id,
            file_name=file_name,
            file_url=file_url,
            file_type="lettre_motivation",
        ))

    db.commit()
    db.refresh(new)

    # Send confirmation email to the candidate
    if email:
        offer = db.query(Offer).filter(Offer.id == offer_id).first()
        offer_title = offer.title if offer else "ce poste"
        candidate_name = f"{first_name} {last_name}".strip()
        send_application_confirmation_email(
            to=email,
            candidate_name=candidate_name,
            offer_title=offer_title,
        )

    return candidature_to_dto(new)


def get_candidature(db: Session, candidature_id: str) -> CandidatureDTO:
    """Get a candidature by ID with evaluation dates."""
    from app.models.interview_evaluation import (
        InterviewEvaluationRH,
        InterviewEvaluationTechnique,
        InterviewEvaluationManager,
    )
    
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    
    # Get evaluation dates
    eval_rh = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.candidature_id == candidature_id,
        InterviewEvaluationRH.is_deleted == False
    ).first()
    
    eval_technique = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.candidature_id == candidature_id,
        InterviewEvaluationTechnique.is_deleted == False
    ).first()
    
    eval_manager = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.candidature_id == candidature_id,
        InterviewEvaluationManager.is_deleted == False
    ).first()
    
    # Create DTO with evaluation dates
    return candidature_to_dto(
        db_cand,
        evaluation_rh_date=eval_rh.date_evaluation if eval_rh else None,
        evaluation_technique_date=eval_technique.date_evaluation if eval_technique else None,
        evaluation_manager_date=eval_manager.date_evaluation if eval_manager else None,
    )


def update_candidature(
    db: Session,
    candidature_id: str,
    data: schemas.CandidatureCreate
) -> CandidatureDTO:
    """Update a candidature."""
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    db_cand.first_name = data.first_name
    db_cand.last_name = data.last_name
    db_cand.phone = data.phone
    db_cand.email = data.email
    db_cand.date_naissance = data.date_naissance

    db.add(db_cand)
    db.commit()
    db.refresh(db_cand)
    return candidature_to_dto(db_cand)


def delete_candidature(db: Session, candidature_id: str) -> CandidatureDTO:
    """Soft delete a candidature."""
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    db_cand.is_deleted = True
    db_cand.date_deleted = datetime.now()

    for att in db_cand.attachments:
        att.is_deleted = True
        att.date_deleted = datetime.now()

    db.add(db_cand)
    db.commit()
    db.refresh(db_cand)
    return candidature_to_dto(db_cand)


def list_candidatures(
    db: Session,
    offer_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    search: Optional[str] = None,
    status: Optional[str] = None,
) -> Tuple[List[CandidatureDTO], int]:
    """List candidatures with filters and pagination."""
    query = db.query(Candidature).filter(Candidature.is_deleted == False)

    if offer_id:
        query = query.filter(Candidature.offer_id == offer_id)
    if status:
        query = query.filter(Candidature.status == status)
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            (Candidature.first_name.ilike(search_pattern)) |
            (Candidature.last_name.ilike(search_pattern)) |
            (Candidature.email.ilike(search_pattern))
        )

    total = query.count()
    candidatures = query.order_by(Candidature.created_at.desc()).offset(skip).limit(limit).all()

    return [candidature_to_dto(c) for c in candidatures], total


def update_candidature_status(
    db: Session,
    candidature_id: str,
    status: str,
    send_email: bool = False,
) -> CandidatureDTO:
    """
    Update candidature status and optionally send decision email.
    DEPRECATED: Utilisez transition_candidature_status pour les nouveaux statuts.
    Cette fonction reste pour compatibilité avec les anciens statuts.
    """
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    # Vérifier s'il s'agit d'un ancien statut pour compatibilité
    old_statuses = ["accepter", "refuser", "entretien"]
    if status in old_statuses:
        db_cand.status = CandidatureStatusEnum[status]
    else:
        # Pour les nouveaux statuts, on les assigne directement
        # (utilisé principalement pour les migrations)
        try:
            db_cand.status = CandidatureStatusEnum[status]
        except KeyError:
            raise HTTPException(status_code=400, detail=f"Statut invalide: {status}")

    db.add(db_cand)
    db.commit()
    db.refresh(db_cand)

    if send_email and db_cand.email:
        try:
            # Récupérer l'offre associée
            offer = db.query(Offer).filter(Offer.id == db_cand.offer_id).first()
            offer_title = offer.title if offer else "ce poste"
            candidate_name = f"{db_cand.first_name} {db_cand.last_name}"
            
            # Envoyer l'email approprié selon le statut
            if status in ["accepter", "accepte"]:
                send_decision_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    status="accepte",
                    interview_date=None,
                )
            elif status in ["refuser", "refuse"]:
                send_rejection_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title,
                    phase="generale"
                )
        except Exception as e:
            logger.error(f"Failed to send email: {e}")

    return candidature_to_dto(db_cand)


def transition_candidature_status(
    db: Session,
    candidature_id: str,
    action: str,
    interview_date: Optional[datetime] = None,
    send_email: bool = False,
) -> CandidatureDTO:
    """
    Transition candidature status using state machine.
    Automatically creates evaluation records when transitioning to evaluation phases.
    
    Args:
        db: Database session
        candidature_id: ID de la candidature
        action: Action à effectuer ("accepter" ou "refuser")
        interview_date: Date d'entretien à affecter à l'évaluation créée
        send_email: Envoyer un email de notification
    
    Returns:
        CandidatureDTO mise à jour
    """
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    # Obtenir le statut actuel
    current_status = db_cand.status
    
    # Utiliser la state machine pour obtenir le prochain statut
    next_status = CandidatureStateMachine.get_next_status(current_status, action)
    
    # Mettre à jour le statut
    db_cand.status = next_status

    db.add(db_cand)
    db.commit()
    db.refresh(db_cand)

    # Créer automatiquement les enregistrements d'évaluation selon le nouveau statut
    if next_status == CandidatureStatusEnum.evaluation_rh:
        # Vérifier si un enregistrement existe déjà
        existing = db.query(InterviewEvaluationRH).filter(
            InterviewEvaluationRH.candidature_id == candidature_id
        ).first()
        if not existing:
            new_eval = InterviewEvaluationRH(
                candidature_id=candidature_id,
                date_entretien=interview_date
            )
            db.add(new_eval)
            db.commit()
    
    elif next_status == CandidatureStatusEnum.evaluation_technique:
        # Vérifier si un enregistrement existe déjà
        existing = db.query(InterviewEvaluationTechnique).filter(
            InterviewEvaluationTechnique.candidature_id == candidature_id
        ).first()
        if not existing:
            new_eval = InterviewEvaluationTechnique(
                candidature_id=candidature_id,
                date_entretien=interview_date
            )
            db.add(new_eval)
            db.commit()
    
    elif next_status == CandidatureStatusEnum.evaluation_manager:
        # Vérifier si un enregistrement existe déjà
        existing = db.query(InterviewEvaluationManager).filter(
            InterviewEvaluationManager.candidature_id == candidature_id
        ).first()
        if not existing:
            new_eval = InterviewEvaluationManager(
                candidature_id=candidature_id,
                date_entretien=interview_date
            )
            db.add(new_eval)
            db.commit()

    # Envoyer un email si demandé
    if send_email and db_cand.email:
        try:
            # Récupérer l'offre associée
            offer = db.query(Offer).filter(Offer.id == db_cand.offer_id).first()
            offer_title = offer.title if offer else "ce poste"
            candidate_name = f"{db_cand.first_name} {db_cand.last_name}"
            
            # Envoyer l'email approprié selon le nouveau statut
            if next_status == CandidatureStatusEnum.evaluation_rh and action == "accepter":
                send_evaluation_rh_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title,
                    interview_date=interview_date
                )
            elif next_status == CandidatureStatusEnum.evaluation_technique and action == "accepter":
                send_evaluation_technique_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title,
                    interview_date=interview_date
                )
            elif next_status == CandidatureStatusEnum.evaluation_manager and action == "accepter":
                send_evaluation_manager_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title,
                    interview_date=interview_date
                )
            elif next_status == CandidatureStatusEnum.accepte:
                send_hired_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title
                )
            elif action == "refuser" or next_status == CandidatureStatusEnum.refuse:
                # Déterminer la phase de refus
                phase = "generale"
                if current_status == CandidatureStatusEnum.evaluation_rh:
                    phase = "rh"
                elif current_status == CandidatureStatusEnum.evaluation_technique:
                    phase = "technique"
                elif current_status == CandidatureStatusEnum.evaluation_manager:
                    phase = "manager"
                
                send_rejection_email(
                    to=db_cand.email,
                    candidate_name=candidate_name,
                    offer_title=offer_title,
                    phase=phase
                )
        except Exception as e:
            import traceback
            logger.error(f"Failed to send email: {e}")
            logger.error(f"Full traceback: {traceback.format_exc()}")

    return candidature_to_dto(db_cand)


def get_candidature_available_actions(db: Session, candidature_id: str) -> List[str]:
    """
    Get available actions for a candidature based on its current status.
    
    Args:
        db: Database session
        candidature_id: ID de la candidature
    
    Returns:
        Liste des actions disponibles
    """
    db_cand = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    
    return CandidatureStateMachine.get_available_actions(db_cand.status)


def get_my_candidatures(db: Session, email: str, user_id: Optional[str] = None) -> List[schemas.MyCandidatureItem]:
    """Get candidatures for a specific user (by user_id or email) with evaluation dates."""
    from sqlalchemy import or_
    from app.models.interview_evaluation import (
        InterviewEvaluationRH,
        InterviewEvaluationTechnique,
        InterviewEvaluationManager,
    )
    
    filters = [Candidature.is_deleted == False, Offer.is_deleted == False]
    if user_id:
        filters.append(or_(Candidature.user_id == user_id, Candidature.email == email))
    else:
        filters.append(Candidature.email == email)
    
    # Query both Candidature and Offer in one query
    results = (
        db.query(Candidature, Offer)
        .join(Offer, Candidature.offer_id == Offer.id)
        .filter(*filters)
        .order_by(Candidature.created_at.desc())
        .all()
    )

    items = []
    for c, offer in results:
        # Get evaluation dates for each candidature
        eval_rh = db.query(InterviewEvaluationRH).filter(
            InterviewEvaluationRH.candidature_id == c.id,
            InterviewEvaluationRH.is_deleted == False
        ).first()
        
        eval_technique = db.query(InterviewEvaluationTechnique).filter(
            InterviewEvaluationTechnique.candidature_id == c.id,
            InterviewEvaluationTechnique.is_deleted == False
        ).first()
        
        eval_manager = db.query(InterviewEvaluationManager).filter(
            InterviewEvaluationManager.candidature_id == c.id,
            InterviewEvaluationManager.is_deleted == False
        ).first()
        
        items.append(
            schemas.MyCandidatureItem(
                id=c.id,
                offer_id=c.offer_id,
                offer_title=offer.title,
                status=c.status.value if c.status else "en_cours",
                created_at=c.created_at,
                evaluation_rh_date=eval_rh.date_evaluation if eval_rh else None,
                evaluation_technique_date=eval_technique.date_evaluation if eval_technique else None,
                evaluation_manager_date=eval_manager.date_evaluation if eval_manager else None,
            )
        )
    
    return items


def get_diagnostic_offers(db: Session) -> List[schemas.DiagnosticOfferItem]:
    """Get list of offers for diagnostic."""
    offers = (
        db.query(Offer)
        .filter(Offer.is_deleted == False)
        .order_by(Offer.date_creation.desc())
        .all()
    )
    return [schemas.DiagnosticOfferItem(id=o.id, title=o.title) for o in offers]


def get_diagnostic_candidatures(db: Session, offer_id: str) -> List[schemas.DiagnosticCandidatureItem]:
    """Get candidatures for diagnostic for a specific offer."""
    items = (
        db.query(Candidature)
        .filter(Candidature.offer_id == offer_id, Candidature.is_deleted == False)
        .order_by(Candidature.created_at.desc())
        .all()
    )
    return [
        schemas.DiagnosticCandidatureItem(
            id=c.id,
            full_name=f"{c.first_name} {c.last_name}",
            email=c.email,
            status=c.status.value if c.status else None,
            created_at=c.created_at,
        )
        for c in items
    ]


def compare_candidatures(
    db: Session,
    offer_id: str,
    candidature_ids: List[str],
    criteria: List[str]
) -> schemas.DiagnosticCompareResponse:
    """Compare candidatures based on diagnostic criteria."""
    db_offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    offer_reference_text = build_offer_reference_text(db_offer)
    results = []

    for cand_id in candidature_ids:
        db_cand = db.query(Candidature).filter(Candidature.id == cand_id).first()
        if not db_cand:
            continue

        # Get CV attachment
        cv_att = next(
            (a for a in db_cand.attachments if a.file_type == "cv" and not a.is_deleted),
            None
        )
        if not cv_att:
            continue

        # Parse CV
        full_path = os.path.join(UPLOAD_DIR, os.path.basename(cv_att.file_url))
        if not os.path.exists(full_path):
            continue

        try:
            parsed = parse_cv(full_path)
        except Exception as e:
            print(f"[WARNING] Error parsing CV for candidature {db_cand.id}: {str(e)}")
            continue
            
        score_summary, criterion_content_map, criterion_score_map = compute_diagnostic_scores(
            criteria, offer_reference_text, parsed
        )

        # Build criteria details
        criteria_details = [
            {
                "criterion": crit,
                "score": criterion_score_map.get(crit, 0.0),
                "content": criterion_content_map.get(crit, "")[:200],
            }
            for crit in criteria
        ]

        results.append(
            schemas.DiagnosticCompareRow(
                candidature_id=db_cand.id,
                full_name=f"{db_cand.first_name} {db_cand.last_name}",
                email=db_cand.email,
                score_offer=score_summary["score_offer"],
                score_profile=score_summary["score_profile"],
                score_skills=score_summary["score_skills"],
                score_formation=score_summary["score_formation"],
                score_experience=score_summary["score_experience"],
                score_languages=score_summary["score_languages"],
                score_certifications=score_summary["score_certifications"],
                total_score=score_summary["total_score"],
                criteria_details=criteria_details,
            )
        )

    # Sort by total_score descending
    results.sort(key=lambda r: r.total_score, reverse=True)

    return schemas.DiagnosticCompareResponse(
        offer_id=db_offer.id,
        offer_title=db_offer.title,
        criteria=criteria,
        results=results,
    )


def get_interview_calendar_events(db: Session) -> List[schemas.InterviewCalendarEvent]:
    """Get interview calendar events.
    DEPRECATED: Use the new interview evaluation system instead.
    This function now returns an empty list for backward compatibility.
    """
    # Deprecated: interviews are now managed through the interview_evaluations tables
    return []


# ========== Attachment Functions ==========

def create_attachment(
    db: Session,
    candidature_id: str,
    data: schemas.AttachmentCreate
) -> AttachmentDTO:
    """Create an attachment for a candidature."""
    db_cand = db.query(Candidature).filter(Candidature.id == candidature_id).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")

    new_att = Attachment(
        candidature_id=candidature_id,
        file_name=data.file_name,
        file_url=data.file_url,
        file_type=data.file_type,
    )
    db.add(new_att)
    db.commit()
    db.refresh(new_att)
    return attachment_to_dto(new_att)


def list_attachments(db: Session, candidature_id: str) -> List[AttachmentDTO]:
    """List attachments for a candidature."""
    attachments = (
        db.query(Attachment)
        .filter(Attachment.candidature_id == candidature_id, Attachment.is_deleted == False)
        .all()
    )
    return [attachment_to_dto(a) for a in attachments]


def get_attachment(db: Session, attachment_id: str) -> Attachment:
    """Get an attachment by ID."""
    db_att = db.query(Attachment).filter(
        Attachment.id == attachment_id,
        Attachment.is_deleted == False
    ).first()
    if not db_att:
        raise HTTPException(status_code=404, detail="Attachment not found")
    return db_att


# ========== Export Functions ==========

def export_candidatures_excel(db: Session, offer_id: Optional[str] = None) -> io.BytesIO:
    """Export candidatures to Excel."""
    query = db.query(Candidature).filter(Candidature.is_deleted == False)
    if offer_id:
        query = query.filter(Candidature.offer_id == offer_id)

    candidatures = query.order_by(Candidature.created_at.desc()).all()

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Candidatures"

    # Headers
    headers = [
        "ID", "Prénom", "Nom", "Email", "Téléphone", "Date de naissance",
        "Statut", "Date de création", "Offre ID"
    ]
    sheet.append(headers)

    # Style headers
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for c in candidatures:
        sheet.append([
            c.id,
            c.first_name,
            c.last_name,
            c.email or "",
            c.phone or "",
            c.date_naissance.isoformat() if c.date_naissance else "",
            c.status.value if c.status else "",
            c.created_at.isoformat() if c.created_at else "",
            c.offer_id,
        ])

    # Auto-adjust column widths
    for column in sheet.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        sheet.column_dimensions[column_letter].width = adjusted_width

    # Save to BytesIO
    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def export_cv_details_excel(db: Session, offer_id: Optional[str] = None) -> io.BytesIO:
    """Export CV details with diagnostic scores to Excel."""
    query = db.query(Candidature).filter(Candidature.is_deleted == False)
    if offer_id:
        query = query.filter(Candidature.offer_id == offer_id)
        db_offer = db.query(Offer).filter(Offer.id == offer_id).first()
        if not db_offer:
            raise HTTPException(status_code=404, detail="Offer not found")
        offer_reference_text = build_offer_reference_text(db_offer)
    else:
        offer_reference_text = ""

    candidatures = query.order_by(Candidature.created_at.desc()).all()

    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "CV Details"

    # Headers
    headers = [
        "ID", "Prénom", "Nom", "Email", "Téléphone", "Date de naissance",
        "Score Global", "Score Profil", "Score Compétences", "Score Formation",
        "Score Expérience", "Score Langues", "Score Certifications",
        "Profil", "Compétences", "Formation", "Expériences"
    ]
    sheet.append(headers)

    # Style headers
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Data rows
    for c in candidatures:
        cv_att = next((a for a in c.attachments if a.file_type == "cv" and not a.is_deleted), None)
        if cv_att:
            full_path = os.path.join(UPLOAD_DIR, os.path.basename(cv_att.file_url))
            if os.path.exists(full_path):
                try:
                    parsed = parse_cv(full_path)
                    score_summary, _, _ = compute_diagnostic_scores(
                        DIAGNOSTIC_DEFAULT_CRITERIA, offer_reference_text, parsed
                    )
                except Exception as e:
                    print(f"[WARNING] Error parsing CV for candidature {c.id}: {str(e)}")
                    parsed = {}
                    score_summary = {k: 0.0 for k in [
                        "total_score", "score_profile", "score_skills", "score_formation",
                        "score_experience", "score_languages", "score_certifications"
                    ]}
            else:
                parsed = {}
                score_summary = {k: 0.0 for k in [
                    "total_score", "score_profile", "score_skills", "score_formation",
                    "score_experience", "score_languages", "score_certifications"
                ]}
        else:
            parsed = {}
            score_summary = {k: 0.0 for k in [
                "total_score", "score_profile", "score_skills", "score_formation",
                "score_experience", "score_languages", "score_certifications"
            ]}

        sheet.append([
            c.id,
            c.first_name,
            c.last_name,
            c.email or "",
            c.phone or "",
            c.date_naissance.isoformat() if c.date_naissance else "",
            score_summary.get("total_score", 0.0),
            score_summary.get("score_profile", 0.0),
            score_summary.get("score_skills", 0.0),
            score_summary.get("score_formation", 0.0),
            score_summary.get("score_experience", 0.0),
            score_summary.get("score_languages", 0.0),
            score_summary.get("score_certifications", 0.0),
            parsed.get("profile", "")[:200],
            parsed.get("skills", "")[:200],
            parsed.get("education", "")[:200],
            parsed.get("experiences", "")[:200],
        ])

    # Auto-adjust column widths
    for column in sheet.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(cell.value)
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        sheet.column_dimensions[column_letter].width = adjusted_width

    # Save to BytesIO
    output = io.BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


# ========== LLM-based Comparison ==========

def compare_candidatures_with_llm(
    db: Session,
    offer_id: str,
    candidature_ids: List[str],
    criteria: Optional[List[str]] = None
) -> Dict:
    """
    Compare candidatures using LLM (Groq) for intelligent analysis.
    
    Args:
        db: Database session
        offer_id: ID of the offer
        candidature_ids: List of candidature IDs to compare
        criteria: Optional evaluation criteria
    
    Returns:
        Dict with LLM analysis, rankings, and recommendations
    """
    from app.services import llm_service
    
    # Get offer
    db_offer = db.query(Offer).filter(Offer.id == offer_id).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    # Prepare candidates data
    candidates = []
    
    for cand_id in candidature_ids:
        db_cand = db.query(Candidature).filter(Candidature.id == cand_id).first()
        if not db_cand:
            continue
        
        # Get CV attachment
        cv_att = next(
            (a for a in db_cand.attachments if a.file_type == "cv" and not a.is_deleted),
            None
        )
        
        cv_content = ""
        if cv_att:
            full_path = os.path.join(UPLOAD_DIR, os.path.basename(cv_att.file_url))
            if os.path.exists(full_path):
                try:
                    parsed = parse_cv(full_path)
                    # Combine all CV sections into readable text
                    cv_content = f"""
Profil: {parsed.get('profile', 'N/A')}

Compétences: {parsed.get('skills', 'N/A')}

Formation: {parsed.get('education', 'N/A')}

Expériences: {parsed.get('experiences', 'N/A')}

Langues: {parsed.get('languages', 'N/A')}

Certifications: {parsed.get('certifications', 'N/A')}

Projets: {parsed.get('projects', 'N/A')}
"""
                except FileNotFoundError as e:
                    cv_content = f"Erreur: Fichier CV non trouvé - {str(e)}"
                except ValueError as e:
                    cv_content = f"Erreur: {str(e)}"
                except ImportError as e:
                    cv_content = f"Erreur de configuration: {str(e)}"
                except Exception as e:
                    import traceback
                    error_detail = f"Erreur de lecture du CV ({cv_att.file_name}): {str(e)}\n"
                    error_detail += f"Type d'erreur: {type(e).__name__}\n"
                    error_detail += f"Chemin: {full_path}"
                    print(f"[ERROR] {error_detail}")
                    print(traceback.format_exc())
                    cv_content = error_detail
            else:
                cv_content = f"Erreur: Fichier CV introuvable au chemin: {full_path}"
        
        candidates.append({
            "id": db_cand.id,
            "name": f"{db_cand.first_name} {db_cand.last_name}",
            "email": db_cand.email or "N/A",
            "cv_content": cv_content or "CV non disponible"
        })
    
    if not candidates:
        raise HTTPException(
            status_code=400,
            detail="Aucun candidat avec CV disponible pour la comparaison"
        )
    
    # Call LLM service
    result = llm_service.compare_cvs_with_llm(
        offer_title=db_offer.title,
        offer_description=db_offer.description or "",
        candidates=candidates,
        criteria=criteria
    )
    
    # Add offer and candidature details to result
    result["offer"] = {
        "id": db_offer.id,
        "title": db_offer.title,
        "description": db_offer.description
    }
    result["candidates"] = [
        {
            "id": c["id"],
            "name": c["name"],
            "email": c["email"]
        }
        for c in candidates
    ]
    
    return result


def analyze_candidature_with_llm(
    db: Session,
    candidature_id: str
) -> Dict:
    """
    Analyze a single candidature using LLM.
    
    Args:
        db: Database session
        candidature_id: ID of the candidature
    
    Returns:
        Dict with LLM analysis
    """
    from app.services import llm_service
    
    # Get candidature and offer
    db_cand = db.query(Candidature).filter(Candidature.id == candidature_id).first()
    if not db_cand:
        raise HTTPException(status_code=404, detail="Candidature not found")
    
    db_offer = db.query(Offer).filter(Offer.id == db_cand.offer_id).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    # Get CV
    cv_att = next(
        (a for a in db_cand.attachments if a.file_type == "cv" and not a.is_deleted),
        None
    )
    
    if not cv_att:
        raise HTTPException(status_code=404, detail="CV not found for this candidature")
    
    full_path = os.path.join(UPLOAD_DIR, os.path.basename(cv_att.file_url))
    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail=f"CV file not found on disk: {full_path}")
    
    # Parse CV
    try:
        parsed = parse_cv(full_path)
        cv_content = f"""
Profil: {parsed.get('profile', 'N/A')}
Compétences: {parsed.get('skills', 'N/A')}
Formation: {parsed.get('education', 'N/A')}
Expériences: {parsed.get('experiences', 'N/A')}
Langues: {parsed.get('languages', 'N/A')}
Certifications: {parsed.get('certifications', 'N/A')}
"""
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=f"File not found: {str(e)}")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid CV file: {str(e)}")
    except ImportError as e:
        raise HTTPException(status_code=500, detail=f"Server configuration error: {str(e)}")
    except Exception as e:
        import traceback
        error_msg = f"Error parsing CV file {cv_att.file_name}: {str(e)}"
        print(f"[ERROR] {error_msg}")
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=error_msg)
    
    # Call LLM service
    result = llm_service.analyze_single_cv(
        cv_content=cv_content,
        offer_title=db_offer.title,
        offer_description=db_offer.description or ""
    )
    
    # Add metadata
    result["candidature"] = {
        "id": db_cand.id,
        "name": f"{db_cand.first_name} {db_cand.last_name}",
        "email": db_cand.email
    }
    result["offer"] = {
        "id": db_offer.id,
        "title": db_offer.title
    }
    
    return result
