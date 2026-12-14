from app.pipeline.schemas import NormalizedJob, RawJob
from app.pipeline.transformers.cleaner import clean_html_text, compute_content_hash
from app.pipeline.transformers.location import (
    normalize_location,
    normalize_modality,
    normalize_seniority,
)
from app.pipeline.transformers.salary import normalize_salary_to_monthly_mxn
from app.pipeline.transformers.skills import extract_skills


def normalize_job(raw: RawJob, usd_to_mxn_rate: float = 18.5) -> NormalizedJob:
    """Clean, enrich, and normalize a RawJob into a database-ready NormalizedJob."""
    title = clean_html_text(raw.title)[:255] or "Tech Role"
    company = clean_html_text(raw.company)[:255] or "Confidential"
    description_clean = clean_html_text(raw.description)

    modality = normalize_modality(raw.modality_raw, raw.location_raw, title)
    city, state_mx, country = normalize_location(raw.location_raw, modality)
    seniority = normalize_seniority(raw.seniority_raw, title)

    (
        salary_min_mxn,
        salary_max_mxn,
        original_currency,
        original_salary_min,
        original_salary_max,
    ) = normalize_salary_to_monthly_mxn(
        salary_min=raw.salary_min_raw,
        salary_max=raw.salary_max_raw,
        currency=raw.currency_raw,
        period=raw.salary_period_raw,
        usd_to_mxn_rate=usd_to_mxn_rate,
    )

    skills = extract_skills(f"{title}\n{description_clean}", extra_tags=raw.tags)
    content_hash = compute_content_hash(company=company, title=title, city=city)

    return NormalizedJob(
        source=raw.source,
        external_id=str(raw.external_id)[:255],
        content_hash=content_hash,
        title=title,
        company=company,
        city=city,
        state_mx=state_mx,
        country=country,
        modality=modality,
        seniority=seniority,
        salary_min_mxn=salary_min_mxn,
        salary_max_mxn=salary_max_mxn,
        original_currency=original_currency,
        original_salary_min=original_salary_min,
        original_salary_max=original_salary_max,
        description_clean=description_clean,
        apply_url=raw.apply_url[:1024],
        published_at=raw.published_at,
        skills=skills,
    )
