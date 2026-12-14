import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import Job
from app.db.session import get_db
from app.schemas.api import CVAnalysisResponse
from app.services.cv_analyzer import analyze_cv_against_job
from app.services.pdf_parser import PDFExtractionError, extract_text_from_pdf_bytes

router = APIRouter(prefix="/cv", tags=["cv-analyzer"])


@router.post("/analyze", response_model=CVAnalysisResponse)
async def analyze_cv(
    cv_file: UploadFile = File(..., description="Candidate resume in PDF format (max 5 MB)"),
    job_id: str | None = Form(default=None, description="UUID of a stored job posting"),
    custom_job_title: str | None = Form(default=None),
    custom_job_description: str | None = Form(default=None),
    language: str = Form(default="es"),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CVAnalysisResponse:
    filename = (cv_file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported.")

    pdf_bytes = await cv_file.read()
    try:
        cv_text = extract_text_from_pdf_bytes(pdf_bytes)
    except PDFExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    target_title: str
    target_description: str
    target_company: str | None = None

    if job_id:
        try:
            parsed_id = uuid.UUID(job_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid job_id UUID.") from exc

        job = db.scalar(select(Job).where(Job.id == parsed_id))
        if job is None:
            raise HTTPException(status_code=404, detail="Selected job was not found.")
        target_title = job.title
        target_description = job.description_clean
        target_company = job.company
    elif custom_job_description and custom_job_description.strip():
        target_title = (custom_job_title or "Custom Tech Role").strip()
        target_description = custom_job_description.strip()
    else:
        raise HTTPException(
            status_code=400,
            detail="Provide either a stored job_id or a custom_job_description.",
        )

    return analyze_cv_against_job(
        cv_text=cv_text,
        job_title=target_title,
        job_description=target_description,
        company=target_company,
        settings=settings,
        language=language,
    )
