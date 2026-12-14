from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.pipeline.loader import load_jobs
from app.pipeline.seed import build_demo_raw_jobs
from app.pipeline.transformers.normalizer import normalize_job
from tests.conftest import build_minimal_pdf


def _seed_db(db_session: Session) -> None:
    normalized = [normalize_job(raw) for raw in build_demo_raw_jobs()]
    load_jobs(db_session, "demo_seed", normalized)


def test_health_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_jobs_and_analytics_endpoints(api_client: TestClient, db_session: Session) -> None:
    _seed_db(db_session)

    filters_resp = api_client.get("/api/v1/jobs/filters")
    assert filters_resp.status_code == 200
    assert "CDMX" in filters_resp.json()["cities"]

    jobs_resp = api_client.get("/api/v1/jobs", params={"city": "CDMX"})
    assert jobs_resp.status_code == 200
    jobs_body = jobs_resp.json()
    assert jobs_body["total"] >= 1
    assert all(j["city"] == "CDMX" for j in jobs_body["items"])

    overview_resp = api_client.get("/api/v1/analytics/overview")
    assert overview_resp.status_code == 200
    overview = overview_resp.json()
    assert overview["kpis"]["total_jobs"] == 10
    assert overview["kpis"]["median_salary_mxn"] is not None
    assert len(overview["top_skills"]) > 0
    assert len(overview["salary_by_city"]) > 0
    assert len(overview["modality_breakdown"]) > 0


def test_cv_analyzer_with_valid_pdf_and_stored_job(
    api_client: TestClient,
    db_session: Session,
) -> None:
    _seed_db(db_session)
    jobs = api_client.get("/api/v1/jobs", params={"search": "Senior Python"}).json()["items"]
    target_job_id = jobs[0]["id"]

    pdf_bytes = build_minimal_pdf(
        "Victor Melendez - Backend Engineer. Experience with Python, FastAPI, PostgreSQL, "
        "Docker, Git, and REST APIs building microservices in Mexico."
    )
    resp = api_client.post(
        "/api/v1/cv/analyze",
        data={"job_id": target_job_id, "language": "es"},
        files={"cv_file": ("victor_cv.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert 0 <= body["compatibility_score"] <= 100
    assert body["analysis_mode"] == "deterministic_fallback"
    assert "Python" in body["matched_skills"]
    assert len(body["concrete_suggestions"]) >= 1


def test_cv_analyzer_rejects_non_pdf(api_client: TestClient) -> None:
    resp = api_client.post(
        "/api/v1/cv/analyze",
        data={"custom_job_description": "Python FastAPI developer"},
        files={"cv_file": ("resume.txt", b"plain text", "text/plain")},
    )
    assert resp.status_code == 400
