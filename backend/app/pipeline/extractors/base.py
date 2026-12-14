import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.pipeline.schemas import RawJob

logger = logging.getLogger(__name__)

DEFAULT_HEADERS = {
    "User-Agent": "EmpleoTechMX/0.1 (+https://github.com/VictorMelendez4/empleotech-mx)",
    "Accept": "application/json",
}


class BaseExtractor(ABC):
    """Abstract base class for public job API extractors."""

    source_name: str = "unknown"

    def __init__(self, timeout: float = 20.0, max_pages: int = 3) -> None:
        self.timeout = timeout
        self.max_pages = max_pages

    @abstractmethod
    async def extract(self, client: httpx.AsyncClient) -> list[RawJob]:
        """Fetch raw job postings from the public API."""

    async def fetch_json(
        self,
        client: httpx.AsyncClient,
        url: str,
        params: dict[str, Any] | None = None,
        retries: int = 2,
    ) -> Any | None:
        """Perform a polite GET request with 429 Retry-After backoff."""
        for attempt in range(retries + 1):
            try:
                response = await client.get(
                    url,
                    params=params,
                    headers=DEFAULT_HEADERS,
                    timeout=self.timeout,
                )
                if response.status_code == 429:
                    retry_after = float(response.headers.get("Retry-After", "2"))
                    await asyncio.sleep(min(retry_after, 10.0))
                    continue
                if response.status_code >= 400:
                    logger.warning(
                        "[%s] HTTP %s for %s",
                        self.source_name,
                        response.status_code,
                        url,
                    )
                    return None
                return response.json()
            except (httpx.HTTPError, ValueError) as exc:
                logger.warning(
                    "[%s] Request failed (%s/%s) for %s: %s",
                    self.source_name,
                    attempt + 1,
                    retries + 1,
                    url,
                    exc,
                )
                if attempt < retries:
                    await asyncio.sleep(1.0 * (attempt + 1))
        return None
