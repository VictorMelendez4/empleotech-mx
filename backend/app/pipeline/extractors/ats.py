import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import yaml

from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.schemas import RawJob
from app.pipeline.transformers.location import is_mexico_relevant

logger = logging.getLogger(__name__)

DEFAULT_COMPANIES_FILE = Path(__file__).resolve().parent.parent / "companies_mx.yaml"

_TECH_TITLE_KEYWORDS = (
    "engineer",
    "developer",
    "desarrollador",
    "software",
    "data",
    "backend",
    "frontend",
    "full stack",
    "fullstack",
    "devops",
    "sre",
    "cloud",
    "security",
    "qa",
    "test",
    "ml",
    "ai",
    "machine learning",
    "architect",
    "mobile",
    "android",
    "ios",
    "platform",
    "analytics",
    "bi ",
    "tech lead",
    "product manager",
)


def _is_tech_role(title: str, department: str = "") -> bool:
    combined = f"{title} {department}".lower()
    return any(keyword in combined for keyword in _TECH_TITLE_KEYWORDS)


def _load_companies_config(
    config_path: Path = DEFAULT_COMPANIES_FILE,
) -> dict[str, list[dict[str, str]]]:
    if not config_path.exists():
        return {"greenhouse": [], "lever": []}
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return {
        "greenhouse": data.get("greenhouse") or [],
        "lever": data.get("lever") or [],
    }


class PublicATSExtractor(BaseExtractor):
    """Extractor for official public Greenhouse & Lever job board JSON APIs."""

    source_name = "public_ats"

    def __init__(
        self,
        timeout: float = 20.0,
        max_pages: int = 3,
        config_path: Path = DEFAULT_COMPANIES_FILE,
    ) -> None:
        super().__init__(timeout=timeout, max_pages=max_pages)
        self.config_path = config_path

    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        config = _load_companies_config(self.config_path)
        jobs: list[RawJob] = []

        for board in config["greenhouse"]:
            jobs.extend(await self._extract_greenhouse(client, board["slug"], board["name"]))

        for board in config["lever"]:
            jobs.extend(await self._extract_lever(client, board["slug"], board["name"]))

        logger.info(
            "[%s] Extracted %d Mexico tech jobs from public ATS boards", self.source_name, len(jobs)
        )
        return jobs

    async def _extract_greenhouse(
        self,
        client: httpx.AsyncClient,
        slug: str,
        company_name: str,
    ) -> list[RawJob]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
        payload = await self.fetch_json(client, url, params={"content": "true"})
        if not isinstance(payload, dict):
            return []

        results: list[RawJob] = []
        for item in payload.get("jobs") or []:
            title = str(item.get("title") or "")
            location_raw = str((item.get("location") or {}).get("name") or "")
            departments = " ".join(
                str(d.get("name") or "") for d in (item.get("departments") or [])
            )
            if not _is_tech_role(title, departments):
                continue
            if not is_mexico_relevant(location_raw):
                continue

            published_at = None
            updated = item.get("updated_at")
            if isinstance(updated, str):
                try:
                    published_at = datetime.fromisoformat(updated.replace("Z", "+00:00"))
                except ValueError:
                    published_at = None

            results.append(
                RawJob(
                    source=f"greenhouse:{slug}",
                    external_id=str(item.get("id")),
                    title=title,
                    company=company_name,
                    apply_url=str(item.get("absolute_url") or ""),
                    description=str(item.get("content") or ""),
                    location_raw=location_raw,
                    published_at=published_at,
                )
            )
        return results

    async def _extract_lever(
        self,
        client: httpx.AsyncClient,
        slug: str,
        company_name: str,
    ) -> list[RawJob]:
        url = f"https://api.lever.co/v0/postings/{slug}"
        payload = await self.fetch_json(client, url, params={"mode": "json"})
        if not isinstance(payload, list):
            return []

        results: list[RawJob] = []
        for item in payload:
            title = str(item.get("text") or "")
            categories: dict[str, Any] = item.get("categories") or {}
            location_raw = str(categories.get("location") or "")
            team = str(categories.get("team") or categories.get("department") or "")
            workplace_type = str(item.get("workplaceType") or "")

            if not _is_tech_role(title, team):
                continue
            if not is_mexico_relevant(location_raw, workplace_type):
                continue

            created_ms = item.get("createdAt")
            published_at = (
                datetime.fromtimestamp(created_ms / 1000, tz=UTC)
                if isinstance(created_ms, (int, float))
                else None
            )

            desc_parts = [str(item.get("descriptionPlain") or item.get("description") or "")]
            for lst in item.get("lists") or []:
                desc_parts.append(str(lst.get("text") or ""))
                desc_parts.append(str(lst.get("content") or ""))

            results.append(
                RawJob(
                    source=f"lever:{slug}",
                    external_id=str(item.get("id")),
                    title=title,
                    company=company_name,
                    apply_url=str(item.get("hostedUrl") or ""),
                    description="\n".join(desc_parts),
                    location_raw=location_raw,
                    modality_raw=workplace_type,
                    published_at=published_at,
                )
            )
        return results
