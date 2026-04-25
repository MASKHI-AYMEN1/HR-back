"""Service for interview evaluations (RH, Technical, Manager)."""

from typing import Optional, List, Tuple
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.models.interview_evaluation import (
    InterviewEvaluationRH,
    InterviewEvaluationTechnique,
    InterviewEvaluationManager,
    InterviewDecisionEnum,
)
from app.models.offer import Candidature, Offer, CandidatureStatusEnum
from app.dto.interview_evaluation_dto import (
    InterviewEvaluationRHCreate,
    InterviewEvaluationRHUpdate,
    InterviewEvaluationRHDTO,
    InterviewEvaluationTechniqueCreate,
    InterviewEvaluationTechniqueUpdate,
    InterviewEvaluationTechniqueDTO,
    InterviewEvaluationManagerCreate,
    InterviewEvaluationManagerUpdate,
    InterviewEvaluationManagerDTO,
    CandidatureInterviewInfo,
)
from app.services.candidature_state_machine import CandidatureStateMachine
from app.services.google_calendar_service import google_calendar_service


# ============== Helper Functions ==============

def _rh_to_dto(eval: InterviewEvaluationRH) -> InterviewEvaluationRHDTO:
    """Convert RH evaluation model to DTO."""
    scores = [
        eval.score_communication,
        eval.score_experience,
        eval.score_formation,
        eval.score_motivation,
        eval.score_comportement,
    ]
    valid_scores = [s for s in scores if s is not None]
    score_global = sum(valid_scores) / len(valid_scores) if valid_scores else None

    return InterviewEvaluationRHDTO(
        id=eval.id,
        candidature_id=eval.candidature_id,
        evaluator_id=eval.evaluator_id,
        score_communication=eval.score_communication,
        score_experience=eval.score_experience,
        score_formation=eval.score_formation,
        score_motivation=eval.score_motivation,
        score_comportement=eval.score_comportement,
        disponibilite=eval.disponibilite,
        commentaire=eval.commentaire,
        decision=eval.decision,
        date_evaluation=eval.date_evaluation,
        date_modification=eval.date_modification,
        is_deleted=eval.is_deleted,
        is_closed=eval.is_closed,
        score_global=score_global,
    )


def _technique_to_dto(eval: InterviewEvaluationTechnique) -> InterviewEvaluationTechniqueDTO:
    """Convert Technique evaluation model to DTO."""
    return InterviewEvaluationTechniqueDTO(
        id=eval.id,
        candidature_id=eval.candidature_id,
        evaluator_id=eval.evaluator_id,
        points_forts=eval.points_forts,
        points_faibles=eval.points_faibles,
        score_competence_technique=eval.score_competence_technique,
        commentaire=eval.commentaire,
        decision=eval.decision,
        date_evaluation=eval.date_evaluation,
        date_modification=eval.date_modification,
        is_deleted=eval.is_deleted,
        is_closed=eval.is_closed,
    )


def _manager_to_dto(eval: InterviewEvaluationManager) -> InterviewEvaluationManagerDTO:
    """Convert Manager evaluation model to DTO."""
    return InterviewEvaluationManagerDTO(
        id=eval.id,
        candidature_id=eval.candidature_id,
        evaluator_id=eval.evaluator_id,
        commentaire=eval.commentaire,
        decision=eval.decision,
        date_evaluation=eval.date_evaluation,
        date_modification=eval.date_modification,
        is_deleted=eval.is_deleted,
        is_closed=eval.is_closed,
    )


def _update_candidature_status_on_decision(
    db: Session,
    candidature_id: str,
    evaluation_type: str,
    decision: InterviewDecisionEnum
):
    """
    Update candidature status based on interview decision.
    Uses the state machine for transitions.
    Also creates the next evaluation record if accepted.
    """
    if decision == InterviewDecisionEnum.en_attente:
        return  # No status change for pending decisions

    candidature = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    
    if not candidature:
        return

    current_status = candidature.status
    action = "accepter" if decision == InterviewDecisionEnum.accepte else "refuser"

    # Only transition if the candidature is in the expected state for this evaluation type
    expected_statuses = {
        "rh": CandidatureStatusEnum.evaluation_rh,
        "technique": CandidatureStatusEnum.evaluation_technique,
        "manager": CandidatureStatusEnum.evaluation_manager,
    }

    if current_status == expected_statuses.get(evaluation_type):
        try:
            next_status = CandidatureStateMachine.get_next_status(current_status, action)
            candidature.status = next_status
            db.add(candidature)
            
            # If accepted, create the next evaluation record
            if decision == InterviewDecisionEnum.accepte:
                if next_status == CandidatureStatusEnum.evaluation_technique:
                    # Check if evaluation already exists
                    existing = db.query(InterviewEvaluationTechnique).filter(
                        InterviewEvaluationTechnique.candidature_id == candidature_id,
                        InterviewEvaluationTechnique.is_deleted == False
                    ).first()
                    if not existing:
                        new_eval = InterviewEvaluationTechnique(
                            candidature_id=candidature_id
                        )
                        db.add(new_eval)
                
                elif next_status == CandidatureStatusEnum.evaluation_manager:
                    # Check if evaluation already exists
                    existing = db.query(InterviewEvaluationManager).filter(
                        InterviewEvaluationManager.candidature_id == candidature_id,
                        InterviewEvaluationManager.is_deleted == False
                    ).first()
                    if not existing:
                        new_eval = InterviewEvaluationManager(
                            candidature_id=candidature_id
                        )
                        db.add(new_eval)
                
                elif next_status == CandidatureStatusEnum.retenu_definitif:
                    # Final acceptance - no new evaluation to create
                    pass
            
        except HTTPException:
            # If transition is not allowed, don't change status
            pass


# ============== Entretien RH ==============

def create_evaluation_rh(
    db: Session,
    data: InterviewEvaluationRHCreate,
    evaluator_id: str
) -> InterviewEvaluationRHDTO:
    """Create a new RH interview evaluation."""
    # Check if candidature exists
    candidature = db.query(Candidature).filter(
        Candidature.id == data.candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not candidature:
        raise HTTPException(status_code=404, detail="Candidature not found")

    # Check if evaluation already exists
    existing = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.candidature_id == data.candidature_id,
        InterviewEvaluationRH.is_deleted == False
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="RH evaluation already exists for this candidature")

    new_eval = InterviewEvaluationRH(
        candidature_id=data.candidature_id,
        evaluator_id=evaluator_id,
        score_communication=data.score_communication,
        score_experience=data.score_experience,
        score_formation=data.score_formation,
        score_motivation=data.score_motivation,
        score_comportement=data.score_comportement,
        disponibilite=data.disponibilite,
        commentaire=data.commentaire,
        decision=data.decision or InterviewDecisionEnum.en_attente,
        is_closed=(data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]) if data.decision else False,
    )
    db.add(new_eval)
    
    # Update candidature status if decision is made
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, data.candidature_id, "rh", data.decision)
    
    db.commit()
    db.refresh(new_eval)
    return _rh_to_dto(new_eval)


def update_evaluation_rh(
    db: Session,
    evaluation_id: str,
    data: InterviewEvaluationRHUpdate
) -> InterviewEvaluationRHDTO:
    """Update an existing RH interview evaluation."""
    eval_obj = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.id == evaluation_id,
        InterviewEvaluationRH.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="RH evaluation not found")

    update_data = data.model_dump(exclude_unset=True, by_alias=False)
    for key, value in update_data.items():
        setattr(eval_obj, key, value)
    
    eval_obj.date_modification = datetime.utcnow()
    
    # Update is_closed based on decision
    if data.decision:
        eval_obj.is_closed = data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]
    
    # Update candidature status if decision changed
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, eval_obj.candidature_id, "rh", data.decision)
    
    db.add(eval_obj)
    db.commit()
    db.refresh(eval_obj)
    return _rh_to_dto(eval_obj)


def get_evaluation_rh(db: Session, evaluation_id: str) -> InterviewEvaluationRHDTO:
    """Get a specific RH evaluation by ID."""
    eval_obj = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.id == evaluation_id,
        InterviewEvaluationRH.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="RH evaluation not found")
    return _rh_to_dto(eval_obj)


def get_evaluation_rh_by_candidature(db: Session, candidature_id: str) -> Optional[InterviewEvaluationRHDTO]:
    """Get RH evaluation for a specific candidature."""
    eval_obj = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.candidature_id == candidature_id,
        InterviewEvaluationRH.is_deleted == False
    ).first()
    return _rh_to_dto(eval_obj) if eval_obj else None


def list_evaluations_rh(db: Session, skip: int = 0, limit: int = 100) -> List[InterviewEvaluationRHDTO]:
    """List all RH evaluations."""
    evals = db.query(InterviewEvaluationRH).filter(
        InterviewEvaluationRH.is_deleted == False
    ).offset(skip).limit(limit).all()
    return [_rh_to_dto(e) for e in evals]


# ============== Entretien Technique ==============

def create_evaluation_technique(
    db: Session,
    data: InterviewEvaluationTechniqueCreate,
    evaluator_id: str
) -> InterviewEvaluationTechniqueDTO:
    """Create a new Technical interview evaluation."""
    candidature = db.query(Candidature).filter(
        Candidature.id == data.candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not candidature:
        raise HTTPException(status_code=404, detail="Candidature not found")

    existing = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.candidature_id == data.candidature_id,
        InterviewEvaluationTechnique.is_deleted == False
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Technical evaluation already exists for this candidature")

    new_eval = InterviewEvaluationTechnique(
        candidature_id=data.candidature_id,
        evaluator_id=evaluator_id,
        points_forts=data.points_forts,
        points_faibles=data.points_faibles,
        score_competence_technique=data.score_competence_technique,
        commentaire=data.commentaire,
        decision=data.decision or InterviewDecisionEnum.en_attente,
        is_closed=(data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]) if data.decision else False,
    )
    db.add(new_eval)
    
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, data.candidature_id, "technique", data.decision)
    
    db.commit()
    db.refresh(new_eval)
    return _technique_to_dto(new_eval)


def update_evaluation_technique(
    db: Session,
    evaluation_id: str,
    data: InterviewEvaluationTechniqueUpdate
) -> InterviewEvaluationTechniqueDTO:
    """Update an existing Technical interview evaluation."""
    eval_obj = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.id == evaluation_id,
        InterviewEvaluationTechnique.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="Technical evaluation not found")

    update_data = data.model_dump(exclude_unset=True, by_alias=False)
    for key, value in update_data.items():
        setattr(eval_obj, key, value)
    
    eval_obj.date_modification = datetime.utcnow()
    
    # Update is_closed based on decision
    if data.decision:
        eval_obj.is_closed = data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]
    
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, eval_obj.candidature_id, "technique", data.decision)
    
    db.add(eval_obj)
    db.commit()
    db.refresh(eval_obj)
    return _technique_to_dto(eval_obj)


def get_evaluation_technique(db: Session, evaluation_id: str) -> InterviewEvaluationTechniqueDTO:
    """Get a specific Technical evaluation by ID."""
    eval_obj = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.id == evaluation_id,
        InterviewEvaluationTechnique.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="Technical evaluation not found")
    return _technique_to_dto(eval_obj)


def get_evaluation_technique_by_candidature(db: Session, candidature_id: str) -> Optional[InterviewEvaluationTechniqueDTO]:
    """Get Technical evaluation for a specific candidature."""
    eval_obj = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.candidature_id == candidature_id,
        InterviewEvaluationTechnique.is_deleted == False
    ).first()
    return _technique_to_dto(eval_obj) if eval_obj else None


def list_evaluations_technique(db: Session, skip: int = 0, limit: int = 100) -> List[InterviewEvaluationTechniqueDTO]:
    """List all Technical evaluations."""
    evals = db.query(InterviewEvaluationTechnique).filter(
        InterviewEvaluationTechnique.is_deleted == False
    ).offset(skip).limit(limit).all()
    return [_technique_to_dto(e) for e in evals]


# ============== Entretien Manager ==============

def create_evaluation_manager(
    db: Session,
    data: InterviewEvaluationManagerCreate,
    evaluator_id: str
) -> InterviewEvaluationManagerDTO:
    """Create a new Manager interview evaluation."""
    candidature = db.query(Candidature).filter(
        Candidature.id == data.candidature_id,
        Candidature.is_deleted == False
    ).first()
    if not candidature:
        raise HTTPException(status_code=404, detail="Candidature not found")

    existing = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.candidature_id == data.candidature_id,
        InterviewEvaluationManager.is_deleted == False
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Manager evaluation already exists for this candidature")

    new_eval = InterviewEvaluationManager(
        candidature_id=data.candidature_id,
        evaluator_id=evaluator_id,
        commentaire=data.commentaire,
        decision=data.decision or InterviewDecisionEnum.en_attente,
        is_closed=(data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]) if data.decision else False,
    )
    db.add(new_eval)
    
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, data.candidature_id, "manager", data.decision)
    
    db.commit()
    db.refresh(new_eval)
    return _manager_to_dto(new_eval)


def update_evaluation_manager(
    db: Session,
    evaluation_id: str,
    data: InterviewEvaluationManagerUpdate
) -> InterviewEvaluationManagerDTO:
    """Update an existing Manager interview evaluation."""
    eval_obj = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.id == evaluation_id,
        InterviewEvaluationManager.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="Manager evaluation not found")

    update_data = data.model_dump(exclude_unset=True, by_alias=False)
    for key, value in update_data.items():
        setattr(eval_obj, key, value)
    
    eval_obj.date_modification = datetime.utcnow()
    
    # Update is_closed based on decision
    if data.decision:
        eval_obj.is_closed = data.decision in [InterviewDecisionEnum.accepte, InterviewDecisionEnum.refuse]
    
    if data.decision and data.decision != InterviewDecisionEnum.en_attente:
        _update_candidature_status_on_decision(db, eval_obj.candidature_id, "manager", data.decision)
    
    db.add(eval_obj)
    db.commit()
    db.refresh(eval_obj)
    return _manager_to_dto(eval_obj)


def get_evaluation_manager(db: Session, evaluation_id: str) -> InterviewEvaluationManagerDTO:
    """Get a specific Manager evaluation by ID."""
    eval_obj = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.id == evaluation_id,
        InterviewEvaluationManager.is_deleted == False
    ).first()
    if not eval_obj:
        raise HTTPException(status_code=404, detail="Manager evaluation not found")
    return _manager_to_dto(eval_obj)


def get_evaluation_manager_by_candidature(db: Session, candidature_id: str) -> Optional[InterviewEvaluationManagerDTO]:
    """Get Manager evaluation for a specific candidature."""
    eval_obj = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.candidature_id == candidature_id,
        InterviewEvaluationManager.is_deleted == False
    ).first()
    return _manager_to_dto(eval_obj) if eval_obj else None


def list_evaluations_manager(db: Session, skip: int = 0, limit: int = 100) -> List[InterviewEvaluationManagerDTO]:
    """List all Manager evaluations."""
    evals = db.query(InterviewEvaluationManager).filter(
        InterviewEvaluationManager.is_deleted == False
    ).offset(skip).limit(limit).all()
    return [_manager_to_dto(e) for e in evals]


# ============== Candidatures by Status for Interviews ==============

def list_candidatures_for_interview_type(
    db: Session,
    interview_type: str,
    page: int = 1,
    page_size: int = 20,
    search: Optional[str] = None,
    is_closed: Optional[bool] = None,
    offer_name: Optional[str] = None,
    candidate_name: Optional[str] = None,
) -> Tuple[List[CandidatureInterviewInfo], int]:
    """
    List all candidatures that have an evaluation of the specified type.
    
    Returns ALL evaluations (closed or not) by default, with optional filtering.
    
    Filters:
    - search: general search on candidate name/email/offer
    - is_closed: filter by evaluation closure status (None = all, True = closed only, False = open only)
    - offer_name: filter by offer title
    - candidate_name: filter by candidate name
    """
    # Determine which evaluation model to use
    if interview_type == "rh":
        EvaluationModel = InterviewEvaluationRH
    elif interview_type == "technique":
        EvaluationModel = InterviewEvaluationTechnique
    elif interview_type == "manager":
        EvaluationModel = InterviewEvaluationManager
    else:
        raise HTTPException(status_code=400, detail=f"Invalid interview type: {interview_type}")

    # Build query joining Candidature, Evaluation, and Offer
    query = db.query(Candidature).join(
        EvaluationModel,
        EvaluationModel.candidature_id == Candidature.id
    ).join(
        Offer,
        Offer.id == Candidature.offer_id
    ).filter(
        Candidature.is_deleted == False,
        Offer.is_deleted == False,
        EvaluationModel.is_deleted == False,
    )

    # Apply is_closed filter at database level
    if is_closed is not None:
        query = query.filter(EvaluationModel.is_closed == is_closed)

    # Apply search filter
    if search:
        search_filter = or_(
            Candidature.first_name.ilike(f"%{search}%"),
            Candidature.last_name.ilike(f"%{search}%"),
            Candidature.email.ilike(f"%{search}%"),
            Offer.title.ilike(f"%{search}%"),
        )
        query = query.filter(search_filter)
    
    # Filter by offer name
    if offer_name:
        query = query.filter(Offer.title.ilike(f"%{offer_name}%"))
    
    # Filter by candidate name
    if candidate_name:
        candidate_filter = or_(
            Candidature.first_name.ilike(f"%{candidate_name}%"),
            Candidature.last_name.ilike(f"%{candidate_name}%"),
        )
        query = query.filter(candidate_filter)

    # Count total results
    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)

    # Get paginated results
    candidatures = query.order_by(Candidature.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    # Build response
    results = []
    for c in candidatures:
        offer = db.query(Offer).filter(Offer.id == c.offer_id).first()
        
        # Get all evaluations for this candidature
        eval_rh = get_evaluation_rh_by_candidature(db, c.id)
        eval_technique = get_evaluation_technique_by_candidature(db, c.id)
        eval_manager = get_evaluation_manager_by_candidature(db, c.id)

        results.append(CandidatureInterviewInfo(
            candidature_id=c.id,
            candidature_name=f"{c.first_name} {c.last_name}",
            candidature_email=c.email,
            candidature_status=c.status.value if c.status else "en_attente",
            offer_id=c.offer_id,
            offer_title=offer.title if offer else "Unknown",
            evaluation_rh=eval_rh,
            evaluation_technique=eval_technique,
            evaluation_manager=eval_manager,
        ))

    return results, total, page, page_size, total_pages


def get_candidature_info(
    db: Session,
    candidature_id: str
) -> CandidatureInterviewInfo:
    """
    Get complete information for a specific candidature including all evaluations.
    """
    candidature = db.query(Candidature).filter(
        Candidature.id == candidature_id,
        Candidature.is_deleted == False
    ).first()
    
    if not candidature:
        raise HTTPException(status_code=404, detail="Candidature not found")

    offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
    
    # Get existing evaluations
    eval_rh = get_evaluation_rh_by_candidature(db, candidature_id)
    eval_technique = get_evaluation_technique_by_candidature(db, candidature_id)
    eval_manager = get_evaluation_manager_by_candidature(db, candidature_id)

    return CandidatureInterviewInfo(
        candidature_id=candidature.id,
        candidature_name=f"{candidature.first_name} {candidature.last_name}",
        candidature_email=candidature.email,
        candidature_status=candidature.status.value if candidature.status else "en_attente",
        offer_id=candidature.offer_id,
        offer_title=offer.title if offer else "Unknown",
        evaluation_rh=eval_rh,
        evaluation_technique=eval_technique,
        evaluation_manager=eval_manager,
    )


def get_all_interviews_for_calendar(
    db: Session,
    interview_type: Optional[str] = None
) -> List[dict]:
    """
    Get all interviews from all three evaluation tables for calendar display.
    Filters by interview_type if specified (rh, technique, manager).
    """
    interviews = []
    
    # Get RH interviews
    if not interview_type or interview_type == "rh":
        rh_evals = db.query(InterviewEvaluationRH).join(
            Candidature, InterviewEvaluationRH.candidature_id == Candidature.id
        ).join(
            Offer, Candidature.offer_id == Offer.id
        ).filter(
            InterviewEvaluationRH.is_deleted == False,
            InterviewEvaluationRH.date_entretien.isnot(None)
        ).all()
        
        for eval in rh_evals:
            candidature = eval.candidature
            offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
            interviews.append({
                "id": eval.id,
                "candidature_id": eval.candidature_id,
                "candidature_name": f"{candidature.first_name} {candidature.last_name}",
                "candidature_email": candidature.email,
                "offer_id": candidature.offer_id,
                "offer_title": offer.title if offer else "Unknown",
                "interview_type": "rh",
                "date_entretien": eval.date_entretien,
                "duree_minutes": eval.duree_minutes,
                "lieu": eval.lieu,
                "meet_link": eval.meet_link,
                "interviewer_email": eval.interviewer_email,
                "notes_entretien": eval.notes_entretien,
                "convocation_sent": eval.convocation_sent,
                "convocation_sent_at": eval.convocation_sent_at,
                "decision": eval.decision.value,
                "date_evaluation": eval.date_evaluation,
            })
    
    # Get Technique interviews
    if not interview_type or interview_type == "technique":
        tech_evals = db.query(InterviewEvaluationTechnique).join(
            Candidature, InterviewEvaluationTechnique.candidature_id == Candidature.id
        ).join(
            Offer, Candidature.offer_id == Offer.id
        ).filter(
            InterviewEvaluationTechnique.is_deleted == False,
            InterviewEvaluationTechnique.date_entretien.isnot(None)
        ).all()
        
        for eval in tech_evals:
            candidature = eval.candidature
            offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
            interviews.append({
                "id": eval.id,
                "candidature_id": eval.candidature_id,
                "candidature_name": f"{candidature.first_name} {candidature.last_name}",
                "candidature_email": candidature.email,
                "offer_id": candidature.offer_id,
                "offer_title": offer.title if offer else "Unknown",
                "interview_type": "technique",
                "date_entretien": eval.date_entretien,
                "duree_minutes": eval.duree_minutes,
                "lieu": eval.lieu,
                "meet_link": eval.meet_link,
                "interviewer_email": eval.interviewer_email,
                "notes_entretien": eval.notes_entretien,
                "convocation_sent": eval.convocation_sent,
                "convocation_sent_at": eval.convocation_sent_at,
                "decision": eval.decision.value,
                "date_evaluation": eval.date_evaluation,
            })
    
    # Get Manager interviews
    if not interview_type or interview_type == "manager":
        mgr_evals = db.query(InterviewEvaluationManager).join(
            Candidature, InterviewEvaluationManager.candidature_id == Candidature.id
        ).join(
            Offer, Candidature.offer_id == Offer.id
        ).filter(
            InterviewEvaluationManager.is_deleted == False,
            InterviewEvaluationManager.date_entretien.isnot(None)
        ).all()
        
        for eval in mgr_evals:
            candidature = eval.candidature
            offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
            interviews.append({
                "id": eval.id,
                "candidature_id": eval.candidature_id,
                "candidature_name": f"{candidature.first_name} {candidature.last_name}",
                "candidature_email": candidature.email,
                "offer_id": candidature.offer_id,
                "offer_title": offer.title if offer else "Unknown",
                "interview_type": "manager",
                "date_entretien": eval.date_entretien,
                "duree_minutes": eval.duree_minutes,
                "lieu": eval.lieu,
                "meet_link": eval.meet_link,
                "interviewer_email": eval.interviewer_email,
                "notes_entretien": eval.notes_entretien,
                "convocation_sent": eval.convocation_sent,
                "convocation_sent_at": eval.convocation_sent_at,
                "decision": eval.decision.value,
                "date_evaluation": eval.date_evaluation,
            })
    
    # Sort by date_entretien
    interviews.sort(key=lambda x: x["date_entretien"] if x["date_entretien"] else datetime.min)
    
    return interviews


def update_interview_scheduling(
    db: Session,
    evaluation_id: str,
    interview_type: str,
    data: dict
) -> dict:
    """
    Update interview scheduling information for any evaluation type.
    
    Args:
        db: Database session
        evaluation_id: ID of the evaluation
        interview_type: Type of interview (rh, technique, manager)
        data: Dictionary with scheduling fields to update
    
    Returns:
        Updated calendar interview data
    """
    from app.models.offer import Offer
    
    # Determine which model to use
    if interview_type == "rh":
        model = InterviewEvaluationRH
    elif interview_type == "technique":
        model = InterviewEvaluationTechnique
    elif interview_type == "manager":
        model = InterviewEvaluationManager
    else:
        raise HTTPException(status_code=400, detail="Invalid interview_type. Must be rh, technique, or manager")
    
    # Get the evaluation
    evaluation = db.query(model).filter(
        model.id == evaluation_id,
        model.is_deleted == False
    ).first()
    
    if not evaluation:
        raise HTTPException(status_code=404, detail=f"{interview_type.upper()} evaluation not found")
    print("Evaluation found:", evaluation.date_entretien)
    
    # Get candidature and offer for Google Calendar
    candidature = evaluation.candidature
    offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
    
    # Check if we need to create/update Google Meet event
    create_meet_event = False
    update_meet_event = False
    google_event_id = evaluation.google_event_id if hasattr(evaluation, 'google_event_id') else None
    
    # Update scheduling fields
    if "date_entretien" in data and data["date_entretien"] is not None:
        evaluation.date_entretien = data["date_entretien"]
        if google_event_id:
            update_meet_event = True
        else:
            create_meet_event = True
    
    if "duree_minutes" in data and data["duree_minutes"] is not None:
        evaluation.duree_minutes = data["duree_minutes"]
        if google_event_id:
            update_meet_event = True
    
    if "lieu" in data:
        evaluation.lieu = data["lieu"]
    if "meet_link" in data:
        evaluation.meet_link = data["meet_link"]
    if "interviewer_email" in data:
        evaluation.interviewer_email = data["interviewer_email"]
        if google_event_id:
            update_meet_event = True
    if "notes_entretien" in data:
        evaluation.notes_entretien = data["notes_entretien"]
    
    # Create or update Google Calendar event with Meet link
    if google_calendar_service.is_enabled() and candidature.email and evaluation.interviewer_email:
        try:
            if create_meet_event and evaluation.date_entretien:
                # Create new Google Calendar event
                print(f"🔄 Creating Google Meet event for {interview_type} interview...")
                event_result = google_calendar_service.create_interview_event(
                    candidate_email=candidature.email,
                    candidate_name=f"{candidature.first_name} {candidature.last_name}",
                    interviewer_email=evaluation.interviewer_email,
                    interview_type=interview_type,
                    offer_title=offer.title if offer else "Unknown Position",
                    start_time=evaluation.date_entretien,
                    duration_minutes=evaluation.duree_minutes or 60,
                    location=evaluation.lieu,
                    additional_notes=evaluation.notes_entretien
                )
                
                if event_result:
                    # Store the generated Meet link and event ID
                    evaluation.meet_link = event_result.get('meet_link')
                    if hasattr(evaluation, 'google_event_id'):
                        evaluation.google_event_id = event_result.get('event_id')
                    evaluation.convocation_sent = True
                    evaluation.convocation_sent_at = datetime.utcnow()
                    print(f"✅ Google Meet link created: {evaluation.meet_link}")
                    
            elif update_meet_event and google_event_id:
                # Update existing Google Calendar event
                print(f"🔄 Updating Google Meet event {google_event_id}...")
                event_result = google_calendar_service.update_interview_event(
                    event_id=google_event_id,
                    start_time=evaluation.date_entretien,
                    duration_minutes=evaluation.duree_minutes,
                    location=evaluation.lieu,
                    additional_notes=evaluation.notes_entretien
                )
                
                if event_result:
                    print(f"✅ Google Meet event updated successfully")
                    
        except Exception as e:
            print(f"⚠️ Failed to create/update Google Meet event: {str(e)}")
            # Continue without failing the whole request
    
    evaluation.date_modification = datetime.utcnow()
    
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    
    # Return calendar format
    candidature = evaluation.candidature
    offer = db.query(Offer).filter(Offer.id == candidature.offer_id).first()
    
    return {
        "id": evaluation.id,
        "candidature_id": evaluation.candidature_id,
        "candidature_name": f"{candidature.first_name} {candidature.last_name}",
        "candidature_email": candidature.email,
        "offer_id": candidature.offer_id,
        "offer_title": offer.title if offer else "Unknown",
        "interview_type": interview_type,
        "date_entretien": evaluation.date_entretien,
        "duree_minutes": evaluation.duree_minutes,
        "lieu": evaluation.lieu,
        "meet_link": evaluation.meet_link,
        "interviewer_email": evaluation.interviewer_email,
        "notes_entretien": evaluation.notes_entretien,
        "convocation_sent": evaluation.convocation_sent,
        "convocation_sent_at": evaluation.convocation_sent_at,
        "decision": evaluation.decision.value,
        "date_evaluation": evaluation.date_evaluation,
    }
