from fastapi import APIRouter, Depends, Query
from typing import Optional
from sqlalchemy.orm import Session
from .. import schemas
from ..database import get_db
from app.models.offer import OfferStatusEnum
from app.services import auth_service, offer_service

router = APIRouter(
    prefix="/api/v1/offers",
    tags=["offers"],
)

@router.post("/", response_model=schemas.OfferResponse, dependencies=[Depends(auth_service.get_current_user)])
def create_offer(offer: schemas.OfferCreate, db: Session = Depends(get_db)):
    """Create a new offer."""
    return schemas.OfferResponse(data=offer_service.create_offer(db, offer))


@router.get("/", response_model=schemas.OffersListResponse)
def list_offers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """List all non-deleted offers."""
    return schemas.OffersListResponse(data=offer_service.list_offers(db, skip, limit))


@router.get("/open", response_model=schemas.OffersListResponse)
def list_open_offers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Return only offers that are not closed and not deleted."""
    return schemas.OffersListResponse(data=offer_service.list_open_offers(db, skip, limit))


@router.get("/by-status", response_model=schemas.OffersPageResponse, dependencies=[Depends(auth_service.get_current_user)])
def list_offers_by_status(
    status: Optional[str] = Query(None, description="ouverte | en_evaluation | cloturee"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Return paginated offers filtered by status."""
    status_enum: Optional[OfferStatusEnum] = OfferStatusEnum(status) if status else None
    result = offer_service.list_offers_by_status(db, status_enum, page, page_size)
    return schemas.OffersPageResponse(**result)


@router.get("/{offer_id}", response_model=schemas.OfferResponse)
def read_offer(offer_id: str, db: Session = Depends(get_db)):
    """Get a specific offer by ID."""
    return schemas.OfferResponse(data=offer_service.get_offer(db, offer_id))


@router.put("/{offer_id}", response_model=schemas.OfferResponse, dependencies=[Depends(auth_service.get_current_user)])
def update_offer(offer_id: str, offer: schemas.OfferUpdate, db: Session = Depends(get_db)):
    """Update an existing offer."""
    return schemas.OfferResponse(data=offer_service.update_offer(db, offer_id, offer))


@router.delete("/{offer_id}", response_model=schemas.OfferResponse, dependencies=[Depends(auth_service.get_current_user)])
def delete_offer(offer_id: str, db: Session = Depends(get_db)):
    """Soft delete an offer."""
    return schemas.OfferResponse(data=offer_service.delete_offer(db, offer_id))


@router.patch("/{offer_id}/close", response_model=schemas.OfferResponse, dependencies=[Depends(auth_service.get_current_user)])
def close_offer(offer_id: str, db: Session = Depends(get_db)):
    """Mark an offer as closed (no longer accepting applications)."""
    return schemas.OfferResponse(data=offer_service.close_offer(db, offer_id))


@router.patch("/{offer_id}/status", response_model=schemas.OfferResponse, dependencies=[Depends(auth_service.get_current_user)])
def update_offer_status(offer_id: str, status_update: schemas.OfferStatusUpdate, db: Session = Depends(get_db)):
    """Update the status of an offer (ouverte, en_evaluation, cloturee)."""
    return schemas.OfferResponse(data=offer_service.update_offer_status(db, offer_id, status_update.status))
