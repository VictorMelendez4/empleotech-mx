from decimal import Decimal

from app.pipeline.transformers.cleaner import clean_html_text, compute_content_hash
from app.pipeline.transformers.location import (
    is_mexico_relevant,
    normalize_location,
    normalize_modality,
    normalize_seniority,
)
from app.pipeline.transformers.salary import normalize_salary_to_monthly_mxn
from app.pipeline.transformers.skills import extract_skills


def test_clean_html_text_strips_tags_and_entities() -> None:
    raw = "<p>Senior <b>Python</b> &amp; FastAPI<br/>Engineer</p>"
    assert clean_html_text(raw) == "Senior Python & FastAPI\nEngineer"


def test_content_hash_is_deterministic_and_case_insensitive() -> None:
    h1 = compute_content_hash("Bitso", "Senior Python Engineer", "CDMX")
    h2 = compute_content_hash("  bitso ", "senior python engineer!", "cdmx")
    assert h1 == h2


def test_mexico_location_and_modality_normalization() -> None:
    assert is_mexico_relevant("Ciudad de México, MX")
    assert is_mexico_relevant("Remote - LATAM")
    assert not is_mexico_relevant("Berlin, Germany", "onsite")

    assert normalize_modality("híbrido", "CDMX") == "hybrid"
    assert normalize_modality("", "Remote - Mexico") == "remote"
    assert normalize_modality("presencial", "Monterrey") == "onsite"

    assert normalize_location("Zapopan, Jalisco", "hybrid") == ("Guadalajara", "Jalisco", "Mexico")
    assert normalize_location("Mexico City", "onsite") == ("CDMX", "Ciudad de México", "Mexico")
    assert normalize_location("Mexico", "remote") == ("Remoto MX", None, "Mexico")


def test_seniority_normalization() -> None:
    assert normalize_seniority("", "Senior Data Engineer") == "senior"
    assert normalize_seniority("semi senior", "Backend Developer") == "mid"
    assert normalize_seniority("", "Junior Frontend React") == "junior"
    assert normalize_seniority("", "Staff Platform Engineer") == "lead"
    assert normalize_seniority("", "Becario de Software") == "intern"


def test_salary_normalization_usd_yearly_and_mxn_monthly() -> None:
    # 60,000 USD/year -> 5,000 USD/month * 18.5 = 92,500 MXN/month
    mxn_min, mxn_max, curr, _, _ = normalize_salary_to_monthly_mxn(
        60000, 72000, "USD", "yearly", usd_to_mxn_rate=18.5
    )
    assert curr == "USD"
    assert mxn_min == Decimal("92500.00")
    assert mxn_max == Decimal("111000.00")

    # Outliers are discarded safely
    out_min, out_max, _, _, _ = normalize_salary_to_monthly_mxn(500, 900, "MXN", "monthly")
    assert out_min is None
    assert out_max is None


def test_skill_extraction_distinguishes_java_and_javascript() -> None:
    skills = extract_skills(
        "Looking for a JavaScript, TypeScript, React, PostgreSQL, C++, and .NET engineer.",
        extra_tags=["Go"],
    )
    slugs = {s.slug for s in skills}
    assert {"javascript", "typescript", "react", "postgresql", "cpp", "dotnet", "go"} <= slugs
    assert "java" not in slugs
