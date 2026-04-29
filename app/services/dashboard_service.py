"""Service layer for dashboard statistics and analytics."""

from typing import List
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.offer import Offer, Candidature, CandidatureStatusEnum
from app.routers.dashboard import (
    KpiStats,
    RecentCandidature,
    RecentOffer,
    MonthlyPoint,
    DashboardStatsResponse,
)


def get_kpi_stats(db: Session) -> KpiStats:
    """Get KPI statistics for dashboard."""
    total_offers = db.query(Offer).filter(Offer.is_deleted == False).count()
    active_offers = db.query(Offer).filter(
        Offer.is_deleted == False,
        Offer.is_closed == False
    ).count()
    closed_offers = db.query(Offer).filter(
        Offer.is_deleted == False,
        Offer.is_closed == True
    ).count()

    total_cands = db.query(Candidature).filter(Candidature.is_deleted == False).count()
    en_attente = db.query(Candidature).filter(
        Candidature.is_deleted == False,
        Candidature.status == CandidatureStatusEnum.en_attente
    ).count()
    accepter = db.query(Candidature).filter(
        Candidature.is_deleted == False,
        Candidature.status == CandidatureStatusEnum.accepte
    ).count()
    refuser = db.query(Candidature).filter(
        Candidature.is_deleted == False,
        Candidature.status.in_([
            CandidatureStatusEnum.refuse,
            CandidatureStatusEnum.refuse_evaluation_rh,
            CandidatureStatusEnum.refuse_evaluation_technique,
            CandidatureStatusEnum.refuse_evaluation_manager
        ])
    ).count()
    entretien = db.query(Candidature).filter(
        Candidature.is_deleted == False,
        Candidature.status.in_([
            CandidatureStatusEnum.evaluation_rh,
            CandidatureStatusEnum.evaluation_technique,
            CandidatureStatusEnum.evaluation_manager
        ])
    ).count()

    return KpiStats(
        total_offers=total_offers,
        active_offers=active_offers,
        closed_offers=closed_offers,
        total_candidatures=total_cands,
        en_attente=en_attente,
        accepter=accepter,
        refuser=refuser,
        entretien=entretien,
    )


def get_recent_candidatures(db: Session, limit: int = 5) -> List[RecentCandidature]:
    """Get recent candidatures."""
    raw_cands = (
        db.query(Candidature)
        .filter(Candidature.is_deleted == False)
        .order_by(Candidature.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        RecentCandidature(
            id=c.id,
            first_name=c.first_name,
            last_name=c.last_name,
            email=c.email,
            status=c.status.value if c.status else "en_attente",
            offer_id=c.offer_id,
            created_at=c.created_at,
        )
        for c in raw_cands
    ]


def get_recent_offers(db: Session, limit: int = 5) -> List[RecentOffer]:
    """Get recent offers with candidature counts."""
    raw_offers = (
        db.query(Offer)
        .filter(Offer.is_deleted == False)
        .order_by(Offer.date_creation.desc())
        .limit(limit)
        .all()
    )
    recent_offers = []
    for o in raw_offers:
        count = db.query(Candidature).filter(
            Candidature.offer_id == o.id,
            Candidature.is_deleted == False
        ).count()
        recent_offers.append(
            RecentOffer(
                id=o.id,
                title=o.title,
                is_closed=o.is_closed,
                date_deadline=o.date_deadline,
                candidatures_count=count,
            )
        )
    return recent_offers


def get_monthly_stats(db: Session, months: int = 6) -> List[MonthlyPoint]:
    """Get monthly candidature statistics."""
    monthly_stats = []
    today = datetime.utcnow()
    
    for i in range(months - 1, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        label = f"{y}-{str(m).zfill(2)}"
        start_dt = datetime(y, m, 1)
        # End of month
        if m == 12:
            end_dt = datetime(y + 1, 1, 1)
        else:
            end_dt = datetime(y, m + 1, 1)

        base_q = db.query(Candidature).filter(
            Candidature.is_deleted == False,
            Candidature.created_at >= start_dt,
            Candidature.created_at < end_dt,
        )
        monthly_stats.append(MonthlyPoint(
            month=label,
            total=base_q.count(),
            accepter=base_q.filter(Candidature.status == CandidatureStatusEnum.accepte).count(),
            refuser=base_q.filter(Candidature.status.in_([
                CandidatureStatusEnum.refuse,
                CandidatureStatusEnum.refuse_evaluation_rh,
                CandidatureStatusEnum.refuse_evaluation_technique,
                CandidatureStatusEnum.refuse_evaluation_manager
            ])).count(),
            en_attente=base_q.filter(Candidature.status == CandidatureStatusEnum.en_attente).count(),
            entretien=base_q.filter(Candidature.status.in_([
                CandidatureStatusEnum.evaluation_rh,
                CandidatureStatusEnum.evaluation_technique,
                CandidatureStatusEnum.evaluation_manager
            ])).count(),
        ))

    return monthly_stats


def get_dashboard_stats(db: Session) -> DashboardStatsResponse:
    """Get complete dashboard statistics."""
    kpi = get_kpi_stats(db)
    recent_candidatures = get_recent_candidatures(db)
    recent_offers = get_recent_offers(db)
    monthly_stats = get_monthly_stats(db)

    return DashboardStatsResponse(
        kpi=kpi,
        recent_candidatures=recent_candidatures,
        recent_offers=recent_offers,
        monthly_stats=monthly_stats,
    )
