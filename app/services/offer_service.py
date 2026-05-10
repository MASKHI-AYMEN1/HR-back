"""Service layer for offer-related business logic."""

from typing import Optional, List
from datetime import datetime
from fastapi import HTTPException
from sqlalchemy.orm import Session
import json

from app.models.offer import Offer, OfferStatusEnum
from app.mappers.offer_mapper import to_dto, from_create, _serialize_type_contrat
from app.dto.offer_dto import OfferDTO
from app import schemas


def create_offer(db: Session, data: schemas.OfferCreate) -> OfferDTO:
    """Create a new offer."""
    now = datetime.now()
    new_offer = from_create(
        title=data.title,
        date_creation=now,
        date_deadline=data.date_deadline,
        description=data.description,
        salary=data.salary,
        niveau=data.niveau,
        experience_domain=data.experience_domain,
        type_contrat=data.type_contrat,
        image=data.image,
    )
    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)
    return to_dto(new_offer)


def list_offers(db: Session, skip: int = 0, limit: int = 100) -> List[OfferDTO]:
    """List all non-deleted offers."""
    offers = (
        db.query(Offer)
        .filter(Offer.is_deleted == False)
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [to_dto(o) for o in offers]


def list_open_offers(db: Session, skip: int = 0, limit: int = 100) -> List[OfferDTO]:
    """List only open (non-closed, non-deleted) offers."""
    offers = (
        db.query(Offer)
        .filter(
            Offer.is_deleted == False,
            Offer.is_closed == False,
        )
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [to_dto(o) for o in offers]


def list_offers_by_status(
    db: Session,
    status: Optional[OfferStatusEnum] = None,
    page: int = 1,
    page_size: int = 20,
) -> dict:
    """List offers filtered by status, paginated."""
    query = db.query(Offer).filter(Offer.is_deleted == False)
    if status:
        query = query.filter(Offer.status == status)
    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    offers = (
        query
        .order_by(Offer.date_creation.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return {
        "data": [to_dto(o) for o in offers],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


def get_offer(db: Session, offer_id: str) -> OfferDTO:
    """Get an offer by ID."""
    db_offer = db.query(Offer).filter(
        Offer.id == offer_id,
        Offer.is_deleted == False
    ).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    return to_dto(db_offer)


def update_offer(db: Session, offer_id: str, data: schemas.OfferUpdate) -> OfferDTO:
    """Update an offer."""
    db_offer = db.query(Offer).filter(
        Offer.id == offer_id,
        Offer.is_deleted == False
    ).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    if data.title is not None:
        db_offer.title = data.title
    if data.date_deadline is not None:
        db_offer.date_deadline = data.date_deadline
    if data.description is not None:
        db_offer.description = data.description
    if data.salary is not None:
        db_offer.salary = data.salary
    if data.niveau is not None:
        db_offer.niveau = data.niveau
    if data.experience_domain is not None:
        db_offer.experience_domain = data.experience_domain
    if data.type_contrat is not None:
        db_offer.type_contrat = _serialize_type_contrat(data.type_contrat)
    if data.image is not None:
        db_offer.image = data.image

    db.add(db_offer)
    db.commit()
    db.refresh(db_offer)
    return to_dto(db_offer)


def delete_offer(db: Session, offer_id: str) -> OfferDTO:
    """Soft delete an offer."""
    db_offer = db.query(Offer).filter(
        Offer.id == offer_id,
        Offer.is_deleted == False
    ).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    db_offer.is_deleted = True
    db_offer.date_deleted = datetime.now()

    db.add(db_offer)
    db.commit()
    db.refresh(db_offer)
    return to_dto(db_offer)


def close_offer(db: Session, offer_id: str) -> OfferDTO:
    """Close an offer (mark as is_closed=True and status=cloturee)."""
    db_offer = db.query(Offer).filter(
        Offer.id == offer_id,
        Offer.is_deleted == False
    ).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    db_offer.is_closed = True
    db_offer.status = OfferStatusEnum.cloturee

    db.add(db_offer)
    db.commit()
    db.refresh(db_offer)
    return to_dto(db_offer)


def update_offer_status(db: Session, offer_id: str, status: OfferStatusEnum) -> OfferDTO:
    """Update offer status."""
    db_offer = db.query(Offer).filter(
        Offer.id == offer_id,
        Offer.is_deleted == False
    ).first()
    if not db_offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    db_offer.status = status
    
    # Sync is_closed with status for backward compatibility
    if status == OfferStatusEnum.cloturee:
        db_offer.is_closed = True
    else:
        db_offer.is_closed = False

    db.add(db_offer)
    db.commit()
    db.refresh(db_offer)
    return to_dto(db_offer)
