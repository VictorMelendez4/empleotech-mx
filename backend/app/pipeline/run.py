import argparse
import asyncio
import logging

import httpx

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.session import SessionLocal
from app.pipeline.extractors.adzuna import AdzunaMexicoExtractor
from app.pipeline.extractors.ats import PublicATSExtractor
from app.pipeline.extractors.base import BaseExtractor
from app.pipeline.extractors.getonbrd import GetOnBoardExtractor
from app.pipeline.extractors.remote_apis import JobicyExtractor, RemotiveExtractor
from app.pipeline.loader import load_jobs
from app.pipeline.seed import build_demo_raw_jobs
from app.pipeline.transformers.normalizer import normalize_job

logger = logging.getLogger(__name__)


def _build_extractors(selected: list[str] | None = None) -> list[BaseExtractor]:
    settings = get_settings()
    all_extractors: dict[str, BaseExtractor] = {
        "getonbrd": GetOnBoardExtractor(
            timeout=settings.http_timeout_seconds,
            max_pages=settings.etl_max_pages_per_source,
        ),
        "ats": PublicATSExtractor(
            timeout=settings.http_timeout_seconds,
            max_pages=settings.etl_max_pages_per_source,
        ),
        "jobicy": JobicyExtractor(
            timeout=settings.http_timeout_seconds,
            max_pages=settings.etl_max_pages_per_source,
        ),
        "remotive": RemotiveExtractor(
            timeout=settings.http_timeout_seconds,
            max_pages=settings.etl_max_pages_per_source,
        ),
        "adzuna": AdzunaMexicoExtractor(
            app_id=settings.adzuna_app_id,
            app_key=settings.adzuna_app_key,
            timeout=settings.http_timeout_seconds,
            max_pages=settings.etl_max_pages_per_source,
        ),
    }
    if not selected:
        return list(all_extractors.values())
    return [all_extractors[name] for name in selected if name in all_extractors]


async def run_pipeline(sources: list[str] | None = None, seed_demo: bool = False) -> None:
    settings = get_settings()
    setup_logging(settings.log_level)

    if seed_demo:
        logger.info("Running ETL in --seed-demo mode with sample Mexican tech jobs...")
        raw_jobs = build_demo_raw_jobs()
        normalized = [normalize_job(raw, settings.usd_to_mxn_rate) for raw in raw_jobs]
        with SessionLocal() as db:
            _, stats = load_jobs(db, "demo_seed", normalized)
        logger.info(
            "Demo seed completed: fetched=%d inserted=%d updated=%d",
            stats.fetched,
            stats.inserted,
            stats.updated,
        )
        return

    extractors = _build_extractors(sources)
    logger.info("Starting ETL pipeline for %d sources...", len(extractors))

    async with httpx.AsyncClient(follow_redirects=True) as client:
        for extractor in extractors:
            try:
                raw_jobs = await extractor.extract(client)
                normalized = [normalize_job(raw, settings.usd_to_mxn_rate) for raw in raw_jobs]
                with SessionLocal() as db:
                    _, stats = load_jobs(db, extractor.source_name, normalized)
                logger.info(
                    "[%s] Loaded: fetched=%d inserted=%d updated=%d",
                    extractor.source_name,
                    stats.fetched,
                    stats.inserted,
                    stats.updated,
                )
            except Exception as exc:
                logger.exception("[%s] Pipeline source failed: %s", extractor.source_name, exc)


def main() -> None:
    parser = argparse.ArgumentParser(description="EmpleoTech MX ETL Pipeline CLI")
    parser.add_argument(
        "--sources",
        nargs="+",
        choices=["getonbrd", "ats", "jobicy", "remotive", "adzuna"],
        help="Optional subset of public API sources to run.",
    )
    parser.add_argument(
        "--seed-demo",
        action="store_true",
        help="Seed database with realistic Mexican tech market sample jobs (offline mode).",
    )
    args = parser.parse_args()
    asyncio.run(run_pipeline(sources=args.sources, seed_demo=args.seed_demo))


if __name__ == "__main__":
    main()
