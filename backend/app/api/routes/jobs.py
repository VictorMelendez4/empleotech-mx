import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Job
from app.db.session import get_db
from app.schemas.api import FilterOptionsResponse, JobRead, JobsListResponse, SkillRead
from app.services.analytics_service import apply_job_filters, get_filter_options

router = APIRouter(prefix="/jobs", tags=["jobs"])


def _serialize_job(job: Job) -> JobRead:
    return JobRead(
        id=job.id,
        source=job.source,
        title=job.title,
        company=job.company,
        city=job.city,
        state_mx=job.state_mx,
        country=job.country,
        modality=job.modality,
        seniority=job.seniority,
        salary_min_mxn=float(job.salary_min_mxn) if job.salary_min_mxn is not None else None,
        salary_max_mxn=float(job.salary_max_mxn) if job.salary_max_mxn is not None else None,
        original_currency=job.original_currency,
        description_clean=job.description_clean,
        apply_url=job.apply_url,
        published_at=job.published_at,
        skills=[SkillRead(slug=s.slug, name=s.name, category=s.category) for s in job.skills],
    )


@router.get("/filters", response_model=FilterOptionsResponse)
def list_filter_options(db: Session = Depends(get_db)) -> FilterOptionsResponse:
    return get_filter_options(db)


@router.get("", response_model=JobsListResponse)
def list_jobs(
    city: str | None = None,
    modality: str | None = None,
    seniority: str | None = None,
    skill: str | None = None,
    search: str | None = None,
    limit: int = Query(default=25, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> JobsListResponse:
    base_stmt = apply_job_filters(
        select(Job),
        city=city,
        modality=modality,
        seniority=seniority,
        skill=skill,
        search=search,
    )
    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0

    items_stmt = (
        base_stmt.options(selectinload(Job.skills))
        .order_by(Job.published_at.desc().nullslast(), Job.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.scalars(items_stmt).all()

    return JobsListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[_serialize_job(job) for job in rows],
    )


@router.get("/{job_id}", response_model=JobRead)
def get_job(job_id: uuid.UUID, db: Session = Depends(get_db)) -> JobRead:
    job = db.scalar(select(Job).options(selectinload(Job.skills)).where(Job.id == job_id))
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return _serialize_job(job)
