import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.models import Job, PipelineRun, Skill
from app.pipeline.schemas import NormalizedJob, SkillMatch


@dataclass(slots=True)
class LoadStats:
    fetched: int = 0
    inserted: int = 0
    updated: int = 0


def _get_or_create_skills(db: Session, skill_matches: list[SkillMatch]) -> list[Skill]:
    if not skill_matches:
        return []

    slugs = [s.slug for s in skill_matches]
    existing = db.scalars(select(Skill).where(Skill.slug.in_(slugs))).all()
    by_slug = {skill.slug: skill for skill in existing}

    result: list[Skill] = []
    for match in skill_matches:
        skill = by_slug.get(match.slug)
        if skill is None:
            skill = Skill(slug=match.slug, name=match.name, category=match.category)
            db.add(skill)
            db.flush()
            by_slug[match.slug] = skill
        result.append(skill)
    return result


def load_jobs(
    db: Session,
    source_label: str,
    jobs: list[NormalizedJob],
) -> tuple[PipelineRun, LoadStats]:
    """Idempotently upsert normalized jobs into PostgreSQL and log the PipelineRun."""
    run = PipelineRun(
        id=uuid.uuid4(),
        source=source_label,
        status="running",
        fetched_count=len(jobs),
        started_at=datetime.now(UTC),
    )
    db.add(run)
    db.flush()

    stats = LoadStats(fetched=len(jobs))
    seen_hashes_in_batch: set[str] = set()

    try:
        for item in jobs:
            if item.content_hash in seen_hashes_in_batch:
                continue
            seen_hashes_in_batch.add(item.content_hash)

            existing = db.scalar(
                select(Job).where(
                    or_(
                        (Job.source == item.source) & (Job.external_id == item.external_id),
                        Job.content_hash == item.content_hash,
                    )
                )
            )
            skill_objs = _get_or_create_skills(db, item.skills)

            if existing is None:
                job = Job(
                    source=item.source,
                    external_id=item.external_id,
                    content_hash=item.content_hash,
                    title=item.title,
                    company=item.company,
                    city=item.city,
                    state_mx=item.state_mx,
                    country=item.country,
                    modality=item.modality,
                    seniority=item.seniority,
                    salary_min_mxn=item.salary_min_mxn,
                    salary_max_mxn=item.salary_max_mxn,
                    original_currency=item.original_currency,
                    original_salary_min=item.original_salary_min,
                    original_salary_max=item.original_salary_max,
                    description_clean=item.description_clean,
                    apply_url=item.apply_url,
                    published_at=item.published_at,
                    pipeline_run_id=run.id,
                    is_active=True,
                )
                job.skills = skill_objs
                db.add(job)
                stats.inserted += 1
            else:
                existing.title = item.title
                existing.city = item.city
                existing.state_mx = item.state_mx
                existing.country = item.country
                existing.modality = item.modality
                existing.seniority = item.seniority
                if item.salary_min_mxn is not None:
                    existing.salary_min_mxn = item.salary_min_mxn
                if item.salary_max_mxn is not None:
                    existing.salary_max_mxn = item.salary_max_mxn
                existing.description_clean = item.description_clean
                existing.apply_url = item.apply_url
                if item.published_at is not None:
                    existing.published_at = item.published_at
                existing.pipeline_run_id = run.id
                existing.is_active = True
                existing.skills = skill_objs
                stats.updated += 1

        run.status = "success"
        run.inserted_count = stats.inserted
        run.updated_count = stats.updated
        run.finished_at = datetime.now(UTC)
        db.commit()
    except Exception as exc:
        db.rollback()
        failed_run = PipelineRun(
            id=uuid.uuid4(),
            source=source_label,
            status="failed",
            fetched_count=len(jobs),
            error_message=str(exc)[:1000],
            started_at=run.started_at,
            finished_at=datetime.now(UTC),
        )
        db.add(failed_run)
        db.commit()
        raise

    return run, stats
