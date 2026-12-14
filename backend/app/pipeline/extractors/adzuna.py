import logging
from datetime import datetime

import httpx

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.schemas import RawJob

logger = logging.getLogger(__name__)

ADZUNA_MX_URL = "https://api.adzuna.com/v1/api/jobs/mx/search/{page}"


class AdzunaMexicoExtractor(BaseExtractor):
    """Optional extractor for Adzuna Mexico official API (requires free API key)."""

    source_name = "adzuna_mx"

    def __init__(
        self,
        app_id: str,
        app_key: str,
        timeout: float = 20.0,
        max_pages: int = 3,
    ) -> None:
        super().__init__(timeout=timeout, max_pages=max_pages)
        self.app_id = app_id.strip()
        self.app_key = app_key.strip()

    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        if not self.app_id or not self.app_key:
            logger.info(
                "[%s] Skipped (ADZUNA_APP_ID / ADZUNA_APP_KEY not configured)", self.source_name
            )
            return []

        jobs: list[RawJob] = []
        for page in range(1, self.max_pages + 1):
            url = ADZUNA_MX_URL.format(page=page)
            payload = await self.fetch_json(
                client,
                url,
                params={
                    "app_id": self.app_id,
                    "app_key": self.app_key,
                    "results_per_page": 50,
                    "what": "software developer engineer data python",
                    "content-type": "application/json",
                },
            )
            if not isinstance(payload, dict):
                break

            results = payload.get("results") or []
            if not results:
                break

            for item in results:
                published_at = None
                created = item.get("created")
                if isinstance(created, str):
                    try:
                        published_at = datetime.fromisoformat(created.replace("Z", "+00:00"))
                    except ValueError:
                        published_at = None

                jobs.append(
                    RawJob(
                        source=self.source_name,
                        external_id=str(item.get("id")),
                        title=str(item.get("title") or "Tech Role"),
                        company=str(
                            (item.get("company") or {}).get("display_name") or "Confidential"
                        ),
                        apply_url=str(item.get("redirect_url") or ""),
                        description=str(item.get("description") or ""),
                        location_raw=str(
                            (item.get("location") or {}).get("display_name") or "Mexico"
                        ),
                        salary_min_raw=item.get("salary_min"),
                        salary_max_raw=item.get("salary_max"),
                        currency_raw="MXN",
                        salary_period_raw="yearly",
                        published_at=published_at,
                    )
                )

        logger.info("[%s] Extracted %d jobs from Adzuna MX", self.source_name, len(jobs))
        return jobs
