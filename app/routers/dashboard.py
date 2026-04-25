from typing import Optional, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime
from pydantic import BaseModel

from ..database import get_db
from ..services import auth_service, dashboard_service


router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
)


# ---------- Response Schemas ----------

class KpiStats(BaseModel):
    total_offers: int
    active_offers: int
    closed_offers: int
    total_candidatures: int
    en_attente: int
    accepter: int
    refuser: int
    entretien: int


class RecentCandidature(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: Optional[str]
    status: str
    offer_id: str
    created_at: Optional[datetime]


class RecentOffer(BaseModel):
    id: str
    title: str
    is_closed: bool
    date_deadline: Optional[datetime]
    candidatures_count: int


class MonthlyPoint(BaseModel):
    month: str       # "YYYY-MM"
    total: int
    accepter: int
    refuser: int
    en_attente: int
    entretien: int


class DashboardStatsResponse(BaseModel):
    kpi: KpiStats
    recent_candidatures: List[RecentCandidature]
    recent_offers: List[RecentOffer]
    monthly_stats: List[MonthlyPoint]


# ---------- Endpoint ----------

@router.get("/stats", response_model=DashboardStatsResponse,
            dependencies=[Depends(auth_service.get_current_user)])
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get dashboard statistics."""
    return dashboard_service.get_dashboard_stats(db)

