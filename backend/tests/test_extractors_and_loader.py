import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Job, PipelineRun
from app.pipeline.extractors.adzuna import AdzunaMexicoExtractor
from app.pipeline.extractors.ats import PublicATSExtractor
from app.pipeline.extractors.getonbrd import GetOnBoardExtractor
from app.pipeline.extractors.remote_apis import JobicyExtractor
from app.pipeline.loader import load_jobs
from app.pipeline.seed import build_demo_raw_jobs
from app.pipeline.transformers.normalizer import normalize_job


@pytest.mark.asyncio
async def test_getonbrd_extractor_parses_mexico_job() -> None:
    sample_payload = {
        "data": [
            {
                "id": "senior-python-dev-123",
                "attributes": {
                    "title": "Senior Python Developer",
                    "description": "<p>FastAPI, PostgreSQL, Docker</p>",
                    "countries": ["Mexico"],
                    "remote": True,
                    "remote_modality": "fully_remote",
                    "min_salary": 4000,
                    "max_salary": 5500,
                    "published_at": 1734000000,
                    "company": {"data": {"attributes": {"name": "TechMX"}}},
                    "seniority": {"data": {"id": "senior"}},
                },
                "links": {"public_url": "https://www.getonbrd.com/jobs/senior-python-dev-123"},
            }
        ]
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if "programming" in str(request.url):
            return httpx.Response(200, json=sample_payload)
        return httpx.Response(200, json={"data": []})

    transport = httpx.MockTransport(handler)
    extractor = GetOnBoardExtractor(max_pages=1)
    async with httpx.AsyncClient(transport=transport) as client:
        jobs = await extractor.extract(client)

    assert len(jobs) == 1
    assert jobs[0].company == "TechMX"
    assert jobs[0].salary_min_raw == 4000


@pytest.mark.asyncio
async def test_jobicy_extractor_parses_remote_jobs() -> None:
    payload = {
        "jobs": [
            {
                "id": 9991,
                "jobTitle": "Data Engineer",
                "companyName": "RemoteCorp",
                "url": "https://jobicy.com/jobs/9991",
                "jobDescription": "Python, SQL, dbt, Snowflake",
                "jobGeo": "Mexico",
                "jobLevel": "Mid",
                "annualSalaryMin": 55000,
                "annualSalaryMax": 70000,
                "salaryCurrency": "USD",
            }
        ]
    }
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    async with httpx.AsyncClient(transport=transport) as client:
        jobs = await JobicyExtractor().extract(client)

    assert len(jobs) == 1
    assert jobs[0].external_id == "9991"


@pytest.mark.asyncio
async def test_adzuna_skips_gracefully_without_keys() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(500))
    extractor = AdzunaMexicoExtractor(app_id="", app_key="")
    async with httpx.AsyncClient(transport=transport) as client:
        jobs = await extractor.extract(client)
    assert jobs == []


@pytest.mark.asyncio
async def test_ats_greenhouse_filters_mexico_tech_jobs(tmp_path) -> None:
    cfg = tmp_path / "companies.yaml"
    cfg.write_text("greenhouse:\n  - slug: bitso\n    name: Bitso\nlever: []\n", encoding="utf-8")

    payload = {
        "jobs": [
            {
                "id": 101,
                "title": "Backend Software Engineer",
                "location": {"name": "Mexico City, Mexico"},
                "absolute_url": "https://boards.greenhouse.io/bitso/jobs/101",
                "content": "<p>Python and AWS</p>",
            },
            {
                "id": 102,
                "title": "Office Receptionist",
                "location": {"name": "Mexico City, Mexico"},
                "absolute_url": "https://boards.greenhouse.io/bitso/jobs/102",
                "content": "<p>Front desk</p>",
            },
        ]
    }
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    extractor = PublicATSExtractor(config_path=cfg)
    async with httpx.AsyncClient(transport=transport) as client:
        jobs = await extractor.extract(client)

    assert len(jobs) == 1
    assert jobs[0].title == "Backend Software Engineer"


def test_loader_is_idempotent_on_repeated_runs(db_session: Session) -> None:
    normalized = [normalize_job(raw) for raw in build_demo_raw_jobs()]

    _, first_stats = load_jobs(db_session, "demo_seed", normalized)
    _, second_stats = load_jobs(db_session, "demo_seed", normalized)

    assert first_stats.inserted == len(normalized)
    assert first_stats.updated == 0
    assert second_stats.inserted == 0
    assert second_stats.updated == len(normalized)

    total_jobs = db_session.scalar(select(func.count(Job.id)))
    total_runs = db_session.scalar(select(func.count(PipelineRun.id)))
    assert total_jobs == len(normalized)
    assert total_runs == 2
