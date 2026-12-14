import logging
from datetime import datetime
from typing import Any

import httpx

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.schemas import RawJob
from app.pipeline.transformers.location import is_mexico_relevant

logger = logging.getLogger(__name__)

JOBICY_API_URL = "https://jobicy.com/api/v2/remote-jobs"
REMOTIVE_API_URL = "https://remotive.com/api/remote-jobs"


def _parse_iso(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class JobicyExtractor(BaseExtractor):
    """Extractor for Jobicy public remote jobs JSON API (Mexico & LATAM)."""

    source_name = "jobicy"

    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        jobs: list[RawJob] = []
        seen_ids: set[str] = set()

        for geo in ("mexico", "latam"):
            payload = await self.fetch_json(
                client,
                JOBICY_API_URL,
                params={"count": 50, "geo": geo},
            )
            if not isinstance(payload, dict):
                continue

            for item in payload.get("jobs") or []:
                ext_id = str(item.get("id") or "").strip()
                if not ext_id or ext_id in seen_ids:
                    continue
                seen_ids.add(ext_id)

                jobs.append(
                    RawJob(
                        source=self.source_name,
                        external_id=ext_id,
                        title=str(item.get("jobTitle") or "Remote Tech Role"),
                        company=str(item.get("companyName") or "Confidential"),
                        apply_url=str(item.get("url") or ""),
                        description=str(item.get("jobDescription") or item.get("jobExcerpt") or ""),
                        location_raw=str(item.get("jobGeo") or f"Remote {geo.upper()}"),
                        modality_raw="remote",
                        seniority_raw=str(item.get("jobLevel") or ""),
                        salary_min_raw=item.get("annualSalaryMin"),
                        salary_max_raw=item.get("annualSalaryMax"),
                        currency_raw=item.get("salaryCurrency") or "USD",
                        salary_period_raw="yearly",
                        published_at=_parse_iso(item.get("pubDate")),
                        tags=[str(t) for t in (item.get("jobIndustry") or []) if t],
                    )
                )

        logger.info("[%s] Extracted %d remote Mexico/LATAM jobs", self.source_name, len(jobs))
        return jobs


class RemotiveExtractor(BaseExtractor):
    """Extractor for Remotive public remote software jobs JSON API."""

    source_name = "remotive"

    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        jobs: list[RawJob] = []
        for category in ("software-dev", "data", "devops-sysadmin"):
            payload = await self.fetch_json(
                client,
                REMOTIVE_API_URL,
                params={"category": category, "limit": 50},
            )
            if not isinstance(payload, dict):
                continue

            for item in payload.get("jobs") or []:
                location_raw = str(item.get("candidate_required_location") or "")
                if not is_mexico_relevant(location_raw, "remote"):
                    continue

                jobs.append(
                    RawJob(
                        source=self.source_name,
                        external_id=str(item.get("id")),
                        title=str(item.get("title") or "Remote Tech Role"),
                        company=str(item.get("company_name") or "Confidential"),
                        apply_url=str(item.get("url") or ""),
                        description=str(item.get("description") or ""),
                        location_raw=location_raw or "Remoto LATAM",
                        modality_raw="remote",
                        published_at=_parse_iso(item.get("publication_date")),
                        tags=[str(t) for t in (item.get("tags") or []) if t],
                    )
                )

        logger.info("[%s] Extracted %d remote Mexico/LATAM jobs", self.source_name, len(jobs))
        return jobs
