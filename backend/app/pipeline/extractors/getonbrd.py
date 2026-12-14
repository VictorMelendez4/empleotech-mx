import logging
from datetime import UTC, datetime
from typing import Any

import httpx

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.schemas import RawJob
from app.pipeline.transformers.location import is_mexico_relevant

logger = logging.getLogger(__name__)

# Official Get on Board public v0 API (no key required; attribution link preserved).
GETONBRD_BASE_URL = "https://www.getonbrd.com/api/v0"
TECH_CATEGORIES = (
    "programming",
    "data-science-analytics",
    "sysadmin-devops-qa",
    "mobile-developer",
    "machine-learning-ai",
    "cybersecurity",
)


def _parse_timestamp(value: Any) -> datetime | None:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=UTC)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


class GetOnBoardExtractor(BaseExtractor):
    """Extractor for Get on Board public v0 JSON:API (LATAM & Mexico tech jobs)."""

    source_name = "getonbrd"

    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        jobs: list[RawJob] = []
        seen_ids: set[str] = set()

        for category in TECH_CATEGORIES:
            for page in range(1, self.max_pages + 1):
                url = f"{GETONBRD_BASE_URL}/categories/{category}/jobs"
                payload = await self.fetch_json(
                    client,
                    url,
                    params={"per_page": 50, "page": page, "expand": '["company"]'},
                )
                if not isinstance(payload, dict):
                    break

                items = payload.get("data") or []
                if not items:
                    break

                for item in items:
                    raw_job = self._parse_item(item)
                    if raw_job and raw_job.external_id not in seen_ids:
                        seen_ids.add(raw_job.external_id)
                        jobs.append(raw_job)

                if len(items) < 50:
                    break

        logger.info("[%s] Extracted %d Mexico/LATAM tech jobs", self.source_name, len(jobs))
        return jobs

    def _parse_item(self, item: dict[str, Any]) -> RawJob | None:
        external_id = str(item.get("id") or "").strip()
        attrs = item.get("attributes") or {}
        if not external_id or not attrs:
            return None

        countries = attrs.get("countries") or []
        remote_zone = str(attrs.get("remote_zone") or "")
        modality_raw = str(attrs.get("remote_modality") or "")
        if attrs.get("remote") and not modality_raw:
            modality_raw = "remote"

        location_parts = [str(c) for c in countries if c]
        if remote_zone:
            location_parts.append(remote_zone)
        location_raw = ", ".join(location_parts) or ("Remoto LATAM" if attrs.get("remote") else "")

        if not is_mexico_relevant(location_raw, modality_raw):
            return None

        company_data = (attrs.get("company") or {}).get("data") or {}
        company_name = (
            (company_data.get("attributes") or {}).get("name")
            or attrs.get("company_name")
            or "Confidential"
        )

        description_parts = [
            str(attrs.get("description_headline") or ""),
            str(attrs.get("description") or ""),
            str(attrs.get("functions") or ""),
            str(attrs.get("desirable") or ""),
        ]
        description = "\n".join(part for part in description_parts if part)

        apply_url = (item.get("links") or {}).get(
            "public_url"
        ) or f"https://www.getonbrd.com/jobs/{external_id}"

        seniority_data = (attrs.get("seniority") or {}).get("data") or {}
        seniority_raw = str(seniority_data.get("id") or attrs.get("seniority_name") or "")

        return RawJob(
            source=self.source_name,
            external_id=external_id,
            title=str(attrs.get("title") or "Tech Role"),
            company=str(company_name),
            apply_url=str(apply_url),
            description=description,
            location_raw=location_raw,
            modality_raw=modality_raw,
            seniority_raw=seniority_raw,
            salary_min_raw=attrs.get("min_salary"),
            salary_max_raw=attrs.get("max_salary"),
            currency_raw="USD" if (attrs.get("min_salary") or attrs.get("max_salary")) else None,
            salary_period_raw="monthly",
            published_at=_parse_timestamp(attrs.get("published_at")),
            tags=[str(t) for t in (attrs.get("tags") or []) if t],
        )
