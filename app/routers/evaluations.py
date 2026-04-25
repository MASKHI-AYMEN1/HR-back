"""API routes for candidature evaluations."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional

from .. import schemas
from ..database import get_db
from app.services import auth_service, evaluation_service
from app.models.user import User

router = APIRouter(
    prefix="/api/v1/evaluations",
    tags=["evaluations"],
)


@router.post(
    "/",
    response_model=schemas.EvaluationResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def create_evaluation(
    evaluation: schemas.EvaluationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_service.get_current_user)
):
    """Create a new evaluation for a candidature (Admin only)."""
    return schemas.EvaluationResponse(
        data=evaluation_service.create_evaluation(db, evaluation, current_user.id)
    )


@router.get(
    "/{evaluation_id}",
    response_model=schemas.EvaluationResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation(evaluation_id: str, db: Session = Depends(get_db)):
    """Get a specific evaluation by ID."""
    return schemas.EvaluationResponse(
        data=evaluation_service.get_evaluation(db, evaluation_id)
    )


@router.get(
    "/candidature/{candidature_id}",
    response_model=schemas.EvaluationResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def get_evaluation_by_candidature(candidature_id: str, db: Session = Depends(get_db)):
    """Get evaluation for a specific candidature."""
    evaluation = evaluation_service.get_evaluation_by_candidature(db, candidature_id)
    if not evaluation:
        raise HTTPException(status_code=404, detail="Evaluation not found for this candidature")
    return schemas.EvaluationResponse(data=evaluation)


@router.get(
    "/offer/{offer_id}",
    response_model=schemas.EvaluationsListResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def list_evaluations_by_offer(offer_id: str, db: Session = Depends(get_db)):
    """List all evaluations for candidatures of a specific offer."""
    return schemas.EvaluationsListResponse(
        data=evaluation_service.list_evaluations_by_offer(db, offer_id)
    )


@router.put(
    "/{evaluation_id}",
    response_model=schemas.EvaluationResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def update_evaluation(
    evaluation_id: str,
    evaluation: schemas.EvaluationUpdate,
    db: Session = Depends(get_db)
):
    """Update an existing evaluation."""
    return schemas.EvaluationResponse(
        data=evaluation_service.update_evaluation(db, evaluation_id, evaluation)
    )


@router.delete(
    "/{evaluation_id}",
    response_model=schemas.EvaluationResponse,
    dependencies=[Depends(auth_service.get_current_user)],
)
def delete_evaluation(evaluation_id: str, db: Session = Depends(get_db)):
    """Soft delete an evaluation."""
    return schemas.EvaluationResponse(
        data=evaluation_service.delete_evaluation(db, evaluation_id)
    )
