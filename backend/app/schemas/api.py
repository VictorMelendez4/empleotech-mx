import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database: str
    gemini_configured: bool


class SkillRead(BaseModel):
    slug: str
    name: str
    category: str


class JobRead(BaseModel):
    id: uuid.UUID
    source: str
    title: str
    company: str
    city: str
    state_mx: str | None = None
    country: str
    modality: str
    seniority: str
    salary_min_mxn: float | None = None
    salary_max_mxn: float | None = None
    original_currency: str | None = None
    description_clean: str
    apply_url: str
    published_at: datetime | None = None
    skills: list[SkillRead] = Field(default_factory=list)


class JobsListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[JobRead]


class FilterOptionsResponse(BaseModel):
    cities: list[str]
    modalities: list[str]
    seniorities: list[str]
    skills: list[SkillRead]


class TopSkillStat(BaseModel):
    slug: str
    name: str
    category: str
    job_count: int
    share_pct: float


class SalaryGroupStat(BaseModel):
    group: str
    job_count: int
    min_mxn: float
    median_mxn: float
    max_mxn: float


class ModalityStat(BaseModel):
    modality: str
    job_count: int
    share_pct: float


class TrendPoint(BaseModel):
    date: str
    job_count: int


class OverviewKPIs(BaseModel):
    total_jobs: int
    jobs_with_salary: int
    median_salary_mxn: float | None = None
    remote_share_pct: float
    top_skill: str | None = None


class AnalyticsOverviewResponse(BaseModel):
    kpis: OverviewKPIs
    top_skills: list[TopSkillStat]
    salary_by_city: list[SalaryGroupStat]
    salary_by_seniority: list[SalaryGroupStat]
    modality_breakdown: list[ModalityStat]
    posting_trend: list[TrendPoint]


class MissingSkillItem(BaseModel):
    skill: str
    priority: str = Field(description="must_have or nice_to_have")
    reason: str


class ScoreBreakdown(BaseModel):
    technical_skills: int = Field(ge=0, le=100)
    experience_alignment: int = Field(ge=0, le=100)
    role_fit: int = Field(ge=0, le=100)


class CVAnalysisPayload(BaseModel):
    """Structured schema enforced for Gemini JSON output."""

    compatibility_score: int = Field(ge=0, le=100)
    score_breakdown: ScoreBreakdown
    matched_skills: list[str]
    missing_skills: list[MissingSkillItem]
    concrete_suggestions: list[str] = Field(min_length=1, max_length=6)
    summary: str


class CVAnalysisResponse(CVAnalysisPayload):
    analysis_mode: str = Field(description="'gemini' or 'deterministic_fallback'")
    model_used: str
    target_job_title: str
    target_company: str | None = None
