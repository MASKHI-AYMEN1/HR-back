"""Service layer for candidature evaluation business logic."""

from typing import Optional, List
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.offer import CandidatureEvaluation, Candidature, Offer, OfferStatusEnum
from app import schemas


def calculate_global_score(evaluation: CandidatureEvaluation) -> Optional[float]:
    """Calculate global score as average of all criteria scores."""
    scores = [
        evaluation.score_competences_techniques,
        evaluation.score_soft_skills,
        evaluation.score_experience,
        evaluation.score_formation,
        evaluation.score_motivation,
        evaluation.score_adequation_poste,
    ]
    
    # Filter out None values
    valid_scores = [s for s in scores if s is not None]
    
    if not valid_scores:
        return None
    
    return round(sum(valid_scores) / len(valid_scores), 2)


def create_evaluation(
    db: Session,
    data: schemas.EvaluationCreate,
    evaluator_id: str
) -> schemas.EvaluationDTO:
    """Create a new evaluation for a candidature."""
    # Verify candidature exists
    candidature = db.query(Candidature).filter(
        Candidature.id == data.candidature_id,
        Candidature.is_deleted == False
    ).first()
    
    if not candidature:
        raise HTTPException(status_code=404, detail="Candidature not found")
    
    # Check if evaluation already exists for this candidature
    existing = db.query(CandidatureEvaluation).filter(
        CandidatureEvaluation.candidature_id == data.candidature_id,
        CandidatureEvaluation.is_deleted == False
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=400,
            detail="An evaluation already exists for this candidature. Use update instead."
        )
    
    # Create evaluation
    evaluation = CandidatureEvaluation(
        candidature_id=data.candidature_id,
        evaluator_id=evaluator_id,
        score_competences_techniques=data.score_competences_techniques,
        score_soft_skills=data.score_soft_skills,
        score_experience=data.score_experience,
        score_formation=data.score_formation,
        score_motivation=data.score_motivation,
        score_adequation_poste=data.score_adequation_poste,
        commentaires=data.commentaires,
        points_forts=data.points_forts,
        points_faibles=data.points_faibles,
        recommandation=data.recommandation,
    )
    
    # Calculate global score
    evaluation.score_global = calculate_global_score(evaluation)
    
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    
    return to_dto(evaluation)


def get_evaluation(db: Session, evaluation_id: str) -> schemas.EvaluationDTO:
    """Get a specific evaluation by ID."""
    evaluation = db.query(CandidatureEvaluation).filter(
        CandidatureEvaluation.id == evaluation_id,
        CandidatureEvaluation.is_deleted == False
    ).first()
    
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    
    return to_dto(evaluation)


def get_evaluation_by_candidature(db: Session, candidature_id: str) -> Optional[schemas.EvaluationDTO]:
    """Get evaluation for a specific candidature."""
    evaluation = db.query(CandidatureEvaluation).filter(
        CandidatureEvaluation.candidature_id == candidature_id,
        CandidatureEvaluation.is_deleted == False
    ).first()
    
    if not evaluation:
        return None
    
    return to_dto(evaluation)


def list_evaluations_by_offer(db: Session, offer_id: str) -> List[schemas.EvaluationDTO]:
    """List all evaluations for candidatures of a specific offer."""
    evaluations = (
        db.query(CandidatureEvaluation)
        .join(Candidature, Candidature.id == CandidatureEvaluation.candidature_id)
        .filter(
            Candidature.offer_id == offer_id,
            Candidature.is_deleted == False,
            CandidatureEvaluation.is_deleted == False
        )
        .all()
    )
    
    return [to_dto(e) for e in evaluations]


def update_evaluation(
    db: Session,
    evaluation_id: str,
    data: schemas.EvaluationUpdate
) -> schemas.EvaluationDTO:
    """Update an existing evaluation."""
    evaluation = db.query(CandidatureEvaluation).filter(
        CandidatureEvaluation.id == evaluation_id,
        CandidatureEvaluation.is_deleted == False
    ).first()
    
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    
    # Update fields if provided
    if data.score_competences_techniques is not None:
        evaluation.score_competences_techniques = data.score_competences_techniques
    if data.score_soft_skills is not None:
        evaluation.score_soft_skills = data.score_soft_skills
    if data.score_experience is not None:
        evaluation.score_experience = data.score_experience
    if data.score_formation is not None:
        evaluation.score_formation = data.score_formation
    if data.score_motivation is not None:
        evaluation.score_motivation = data.score_motivation
    if data.score_adequation_poste is not None:
        evaluation.score_adequation_poste = data.score_adequation_poste
    if data.commentaires is not None:
        evaluation.commentaires = data.commentaires
    if data.points_forts is not None:
        evaluation.points_forts = data.points_forts
    if data.points_faibles is not None:
        evaluation.points_faibles = data.points_faibles
    if data.recommandation is not None:
        evaluation.recommandation = data.recommandation
    
    # Recalculate global score
    evaluation.score_global = calculate_global_score(evaluation)
    evaluation.date_modification = datetime.utcnow()
    
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    
    return to_dto(evaluation)


def delete_evaluation(db: Session, evaluation_id: str) -> schemas.EvaluationDTO:
    """Soft delete an evaluation."""
    evaluation = db.query(CandidatureEvaluation).filter(
        CandidatureEvaluation.id == evaluation_id,
        CandidatureEvaluation.is_deleted == False
    ).first()
    
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    
    evaluation.is_deleted = True
    evaluation.date_deleted = datetime.utcnow()
    
    db.add(evaluation)
    db.commit()
    db.refresh(evaluation)
    
    return to_dto(evaluation)


def to_dto(evaluation: CandidatureEvaluation) -> schemas.EvaluationDTO:
    """Convert CandidatureEvaluation model to DTO."""
    return schemas.EvaluationDTO(
        id=evaluation.id,
        candidature_id=evaluation.candidature_id,
        evaluator_id=evaluation.evaluator_id,
        score_competences_techniques=evaluation.score_competences_techniques,
        score_soft_skills=evaluation.score_soft_skills,
        score_experience=evaluation.score_experience,
        score_formation=evaluation.score_formation,
        score_motivation=evaluation.score_motivation,
        score_adequation_poste=evaluation.score_adequation_poste,
        score_global=evaluation.score_global,
        commentaires=evaluation.commentaires,
        points_forts=evaluation.points_forts,
        points_faibles=evaluation.points_faibles,
        recommandation=evaluation.recommandation,
        date_evaluation=evaluation.date_evaluation,
        date_modification=evaluation.date_modification,
    )
