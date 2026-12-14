import logging

from google import genai
from google.genai import types

from app.core.config import Settings
from app.pipeline.transformers.skills import extract_skills
from app.schemas.api import (
    CVAnalysisPayload,
    CVAnalysisResponse,
    MissingSkillItem,
    ScoreBreakdown,
)

logger = logging.getLogger(__name__)


def _build_prompt(cv_text: str, job_title: str, job_description: str, language: str) -> str:
    lang_instruction = (
        "Write summary, missing skill reasons, and concrete suggestions in clear Spanish."
        if language.lower().startswith("es")
        else "Write summary, missing skill reasons, and concrete suggestions in clear English."
    )
    return (
        "You are an expert senior technical recruiter in the Mexican tech job market.\n"
        "Compare the candidate's CV against the target job posting and return an honest, "
        "evidence-based compatibility analysis.\n"
        f"{lang_instruction}\n"
        "Rules:\n"
        "- Do not invent skills or experience not present in the CV.\n"
        "- Prioritize missing_skills as 'must_have' or 'nice_to_have'.\n"
        "- Provide 3 to 5 concrete, actionable suggestions (specific bullets, projects, or metrics "
        "to add or refine).\n\n"
        f"TARGET JOB TITLE:\n{job_title}\n\n"
        f"TARGET JOB DESCRIPTION:\n{job_description[:8000]}\n\n"
        f"CANDIDATE CV:\n{cv_text[:10000]}\n"
    )


def _deterministic_fallback(
    cv_text: str,
    job_title: str,
    job_description: str,
    company: str | None,
    language: str,
) -> CVAnalysisResponse:
    """Skill-taxonomy fallback when Gemini API key is absent or quota is reached."""
    cv_skills = {s.slug: s.name for s in extract_skills(cv_text)}
    job_skills = {s.slug: s.name for s in extract_skills(f"{job_title}\n{job_description}")}

    matched = sorted(name for slug, name in job_skills.items() if slug in cv_skills)
    missing_names = sorted(name for slug, name in job_skills.items() if slug not in cv_skills)

    skill_score = round(len(matched) / len(job_skills) * 100) if job_skills else 50

    role_fit = min(100, max(25, skill_score + 5))
    exp_score = min(100, max(30, skill_score))
    overall = round(skill_score * 0.6 + exp_score * 0.2 + role_fit * 0.2)

    is_es = language.lower().startswith("es")
    missing_items = [
        MissingSkillItem(
            skill=name,
            priority="must_have" if idx < 3 else "nice_to_have",
            reason=(
                f"Mencionada en la vacante '{job_title}', pero no detectada en el CV."
                if is_es
                else f"Mentioned in '{job_title}' requirements, not detected in the CV."
            ),
        )
        for idx, name in enumerate(missing_names[:8])
    ]

    if is_es:
        suggestions = [
            (
                f"Destaca proyectos concretos usando {', '.join(missing_names[:3])} si tienes "
                "experiencia previa, o crea un proyecto breve en GitHub para cubrir la brecha."
                if missing_names
                else "Cuantifica el impacto de tus proyectos clave (latencia, usuarios, ahorro)."
            ),
            "Incluye resultados medibles en los bullets de experiencia más recientes.",
            f"Ajusta tu perfil profesional en el encabezado para alinearlo al rol '{job_title}'.",
        ]
        summary = (
            f"Análisis determinístico (sin Gemini API): se detectaron {len(matched)} de "
            f"{len(job_skills)} tecnologías solicitadas por la vacante."
        )
    else:
        suggestions = [
            (
                f"Highlight concrete projects using {', '.join(missing_names[:3])} if you have "
                "hands-on experience, or build a focused portfolio project to close the gap."
                if missing_names
                else "Quantify engineering impact across your top projects (latency, scale, cost)."
            ),
            "Add measurable outcomes to your most recent experience bullet points.",
            f"Tailor your top summary section directly toward the '{job_title}' role.",
        ]
        summary = (
            f"Deterministic fallback analysis (no Gemini API key active): matched {len(matched)} "
            f"of {len(job_skills)} technical skills detected in the posting."
        )

    return CVAnalysisResponse(
        compatibility_score=overall,
        score_breakdown=ScoreBreakdown(
            technical_skills=skill_score,
            experience_alignment=exp_score,
            role_fit=role_fit,
        ),
        matched_skills=matched,
        missing_skills=missing_items,
        concrete_suggestions=suggestions,
        summary=summary,
        analysis_mode="deterministic_fallback",
        model_used="skill-taxonomy-v1",
        target_job_title=job_title,
        target_company=company,
    )


def analyze_cv_against_job(
    *,
    cv_text: str,
    job_title: str,
    job_description: str,
    company: str | None,
    settings: Settings,
    language: str = "es",
) -> CVAnalysisResponse:
    """Compare CV text against a job posting using Gemini API with graceful fallback."""
    api_key = settings.gemini_api_key.strip()
    if not api_key:
        logger.info("GEMINI_API_KEY not set; using deterministic CV analyzer fallback.")
        return _deterministic_fallback(cv_text, job_title, job_description, company, language)

    prompt = _build_prompt(cv_text, job_title, job_description, language)
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CVAnalysisPayload,
                temperature=0.2,
            ),
        )
        raw_json = response.text or ""
        parsed = CVAnalysisPayload.model_validate_json(raw_json)
        return CVAnalysisResponse(
            **parsed.model_dump(),
            analysis_mode="gemini",
            model_used=settings.gemini_model,
            target_job_title=job_title,
            target_company=company,
        )
    except Exception as exc:
        logger.warning("Gemini API call failed (%s); falling back to deterministic analyzer.", exc)
        return _deterministic_fallback(cv_text, job_title, job_description, company, language)
