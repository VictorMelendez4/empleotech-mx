from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api import AnalyticsOverviewResponse
from app.services.analytics_service import get_analytics_overview

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/overview", response_model=AnalyticsOverviewResponse)
def analytics_overview(
    city: str | None = None,
    modality: str | None = None,
    seniority: str | None = None,
    skill: str | None = None,
    top_n_skills: int = Query(default=15, ge=5, le=40),
    db: Session = Depends(get_db),
) -> AnalyticsOverviewResponse:
    return get_analytics_overview(
        db,
        city=city,
        modality=modality,
        seniority=seniority,
        skill=skill,
        top_n_skills=top_n_skills,
    )
