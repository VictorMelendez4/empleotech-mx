from collections import Counter, defaultdict
from statistics import median

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Job, Skill
from app.schemas.api import (
    AnalyticsOverviewResponse,
    FilterOptionsResponse,
    ModalityStat,
    OverviewKPIs,
    SalaryGroupStat,
    SkillRead,
    TopSkillStat,
    TrendPoint,
)


def apply_job_filters(
    stmt: Select[tuple[Job]],
    *,
    city: str | None = None,
    modality: str | None = None,
    seniority: str | None = None,
    skill: str | None = None,
    search: str | None = None,
) -> Select[tuple[Job]]:
    stmt = stmt.where(Job.is_active.is_(True))
    if city:
        stmt = stmt.where(Job.city == city)
    if modality:
        stmt = stmt.where(Job.modality == modality)
    if seniority:
        stmt = stmt.where(Job.seniority == seniority)
    if skill:
        stmt = stmt.where(Job.skills.any(Skill.slug == skill))
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Job.title.ilike(pattern)
            | Job.company.ilike(pattern)
            | Job.description_clean.ilike(pattern)
        )
    return stmt


def _job_salary_midpoint(job: Job) -> float | None:
    lo = float(job.salary_min_mxn) if job.salary_min_mxn is not None else None
    hi = float(job.salary_max_mxn) if job.salary_max_mxn is not None else None
    if lo is not None and hi is not None:
        return round((lo + hi) / 2.0, 2)
    return lo if lo is not None else hi


def get_filter_options(db: Session) -> FilterOptionsResponse:
    cities = sorted(db.scalars(select(Job.city).where(Job.is_active.is_(True)).distinct()).all())
    modalities = sorted(
        db.scalars(select(Job.modality).where(Job.is_active.is_(True)).distinct()).all()
    )
    seniorities = sorted(
        db.scalars(select(Job.seniority).where(Job.is_active.is_(True)).distinct()).all()
    )
    skills = db.scalars(select(Skill).order_by(Skill.name)).all()
    return FilterOptionsResponse(
        cities=cities,
        modalities=modalities,
        seniorities=seniorities,
        skills=[SkillRead(slug=s.slug, name=s.name, category=s.category) for s in skills],
    )


def get_analytics_overview(
    db: Session,
    *,
    city: str | None = None,
    modality: str | None = None,
    seniority: str | None = None,
    skill: str | None = None,
    top_n_skills: int = 15,
) -> AnalyticsOverviewResponse:
    stmt = apply_job_filters(
        select(Job).options(selectinload(Job.skills)),
        city=city,
        modality=modality,
        seniority=seniority,
        skill=skill,
    )
    jobs = list(db.scalars(stmt).all())
    total_jobs = len(jobs)

    # Skills demand
    skill_counts: Counter[tuple[str, str, str]] = Counter()
    for job in jobs:
        for sk in job.skills:
            skill_counts[(sk.slug, sk.name, sk.category)] += 1

    top_skills = [
        TopSkillStat(
            slug=slug,
            name=name,
            category=cat,
            job_count=count,
            share_pct=round((count / total_jobs) * 100, 1) if total_jobs else 0.0,
        )
        for (slug, name, cat), count in skill_counts.most_common(top_n_skills)
    ]

    # Salaries by city & seniority
    all_midpoints: list[float] = []
    by_city: dict[str, list[float]] = defaultdict(list)
    by_seniority: dict[str, list[float]] = defaultdict(list)

    for job in jobs:
        mid = _job_salary_midpoint(job)
        if mid is not None:
            all_midpoints.append(mid)
            by_city[job.city].append(mid)
            by_seniority[job.seniority].append(mid)

    def _build_salary_stats(grouped: dict[str, list[float]]) -> list[SalaryGroupStat]:
        rows = [
            SalaryGroupStat(
                group=group_name,
                job_count=len(vals),
                min_mxn=round(min(vals), 2),
                median_mxn=round(median(vals), 2),
                max_mxn=round(max(vals), 2),
            )
            for group_name, vals in grouped.items()
            if vals
        ]
        return sorted(rows, key=lambda r: r.median_mxn, reverse=True)

    # Modality distribution
    mod_counter = Counter(job.modality for job in jobs)
    modality_breakdown = [
        ModalityStat(
            modality=mod,
            job_count=count,
            share_pct=round((count / total_jobs) * 100, 1) if total_jobs else 0.0,
        )
        for mod, count in mod_counter.most_common()
    ]

    # Posting trend by day
    trend_counter: Counter[str] = Counter()
    for job in jobs:
        dt = job.published_at or job.created_at
        if dt is not None:
            trend_counter[dt.date().isoformat()] += 1
    posting_trend = [
        TrendPoint(date=day, job_count=trend_counter[day]) for day in sorted(trend_counter)
    ]

    remote_count = mod_counter.get("remote", 0)
    kpis = OverviewKPIs(
        total_jobs=total_jobs,
        jobs_with_salary=len(all_midpoints),
        median_salary_mxn=round(median(all_midpoints), 2) if all_midpoints else None,
        remote_share_pct=round((remote_count / total_jobs) * 100, 1) if total_jobs else 0.0,
        top_skill=top_skills[0].name if top_skills else None,
    )

    return AnalyticsOverviewResponse(
        kpis=kpis,
        top_skills=top_skills,
        salary_by_city=_build_salary_stats(by_city),
        salary_by_seniority=_build_salary_stats(by_seniority),
        modality_breakdown=modality_breakdown,
        posting_trend=posting_trend,
    )
