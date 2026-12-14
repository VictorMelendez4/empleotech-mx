from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass(slots=True)
class RawJob:
    """Unnormalized job posting fetched from a public API."""

    source: str
    external_id: str
    title: str
    company: str
    apply_url: str
    description: str = ""
    location_raw: str = ""
    modality_raw: str = ""
    seniority_raw: str = ""
    salary_min_raw: float | None = None
    salary_max_raw: float | None = None
    currency_raw: str | None = None
    salary_period_raw: str | None = None  # "monthly" | "yearly" | None
    published_at: datetime | None = None
    tags: list[str] = field(default_factory=list)


@dataclass(slots=True)
class SkillMatch:
    slug: str
    name: str
    category: str


@dataclass(slots=True)
class NormalizedJob:
    """Cleaned, deduplicated, and enriched job ready for database persistence."""

    source: str
    external_id: str
    content_hash: str
    title: str
    company: str
    city: str
    state_mx: str | None
    country: str
    modality: str
    seniority: str
    salary_min_mxn: Decimal | None
    salary_max_mxn: Decimal | None
    original_currency: str | None
    original_salary_min: Decimal | None
    original_salary_max: Decimal | None
    description_clean: str
    apply_url: str
    published_at: datetime | None
    skills: list[SkillMatch] = field(default_factory=list)
