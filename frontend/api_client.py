import os
from typing import Any

import httpx


class APIClientError(RuntimeError):
    """Raised when the FastAPI backend returns an error or is unreachable."""


class EmpleoTechAPIClient:
    """Thin HTTP client for the EmpleoTech MX FastAPI backend."""

    def __init__(self, base_url: str | None = None, timeout: float = 30.0) -> None:
        self.base_url = (base_url or os.getenv("API_BASE_URL", "http://localhost:8000")).rstrip("/")
        self.timeout = timeout

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None and v != ""}
        try:
            response = httpx.get(
                f"{self.base_url}{path}",
                params=clean_params,
                timeout=self.timeout,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as exc:
            raise APIClientError(f"Error connecting to API ({path}): {exc}") from exc

    def get_health(self) -> dict[str, Any]:
        return self._get("/api/v1/health")

    def get_filters(self) -> dict[str, Any]:
        return self._get("/api/v1/jobs/filters")

    def get_analytics_overview(
        self,
        *,
        city: str | None = None,
        modality: str | None = None,
        seniority: str | None = None,
        skill: str | None = None,
    ) -> dict[str, Any]:
        return self._get(
            "/api/v1/analytics/overview",
            params={
                "city": city,
                "modality": modality,
                "seniority": seniority,
                "skill": skill,
            },
        )

    def get_jobs(
        self,
        *,
        city: str | None = None,
        modality: str | None = None,
        seniority: str | None = None,
        skill: str | None = None,
        search: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]:
        return self._get(
            "/api/v1/jobs",
            params={
                "city": city,
                "modality": modality,
                "seniority": seniority,
                "skill": skill,
                "search": search,
                "limit": limit,
                "offset": offset,
            },
        )

    def analyze_cv(
        self,
        *,
        filename: str,
        pdf_bytes: bytes,
        job_id: str | None = None,
        custom_job_title: str | None = None,
        custom_job_description: str | None = None,
        language: str = "es",
    ) -> dict[str, Any]:
        data: dict[str, str] = {"language": language}
        if job_id:
            data["job_id"] = job_id
        if custom_job_title:
            data["custom_job_title"] = custom_job_title
        if custom_job_description:
            data["custom_job_description"] = custom_job_description

        files = {"cv_file": (filename, pdf_bytes, "application/pdf")}
        try:
            response = httpx.post(
                f"{self.base_url}/api/v1/cv/analyze",
                data=data,
                files=files,
                timeout=60.0,
            )
            if response.status_code >= 400:
                detail = response.json().get("detail", response.text)
                raise APIClientError(str(detail))
            return response.json()
        except httpx.HTTPError as exc:
            raise APIClientError(f"CV analysis request failed: {exc}") from exc
