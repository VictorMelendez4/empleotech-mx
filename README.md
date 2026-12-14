# EmpleoTech MX

[![CI](https://github.com/VictorMelendez4/empleotech-mx/actions/workflows/ci.yml/badge.svg)](https://github.com/VictorMelendez4/empleotech-mx/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Plotly-FF4B4B?logo=streamlit&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

An end-to-end data engineering, analytics, and AI portfolio platform focused on the **Mexican tech job market**. Built **100% with free-tier services**, Docker Compose, automated tests, and ToS-compliant public job APIs (zero prohibited scraping of LinkedIn or Indeed).

> **Resumen en Español:**
> **EmpleoTech MX** es una plataforma de analítica del mercado laboral tech en México construida 100 % con herramientas gratuitas. Incluye:
> 1. **Pipeline ETL en Python** que recolecta vacantes únicamente desde **APIs públicas oficiales** (Get on Board, ATS públicos Greenhouse/Lever de empresas que contratan en México, Jobicy, Remotive y Adzuna MX opcional), limpia y normaliza ciudades de México, modalidades, seniority, tecnologías y sueldos en MXN/mes, y carga de forma idempotente en **PostgreSQL**.
> 2. **Tablero interactivo (Streamlit + Plotly + FastAPI)** con las tecnologías más demandadas, mediana salarial por ciudad y nivel, distribución por modalidad (remoto/híbrido/presencial), tendencia temporal y explorador de vacantes.
> 3. **Analizador de CV con IA (Gemini API — capa gratuita)** que procesa tu CV en PDF **solo en memoria** (sin guardarlo en disco), lo compara contra cualquier vacante y devuelve puntaje de compatibilidad, brechas de habilidades y sugerencias concretas de mejora (con modo determinístico de respaldo si no hay API key).

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources["Public Job APIs (ToS-Compliant)"]
        GOB["Get on Board API v0"]
        ATS["Public ATS APIs (Greenhouse & Lever)"]
        REM["Jobicy & Remotive Public APIs"]
        ADZ["Adzuna MX API (Optional Free Key)"]
    end

    subgraph ETL["Python 3.12 ETL Pipeline"]
        EXT["Async Extractors (httpx + backoff)"]
        TRN["Cleaner, MX City & Salary Normalizer"]
        SKL["Tech Skill Taxonomy Extractor"]
        LOD["Idempotent UPSERT Loader"]
    end

    DB[("PostgreSQL 16")]

    subgraph API["FastAPI Backend"]
        ANL["Analytics & Jobs REST API"]
        CV["AI CV Analyzer (pypdf + Gemini API)"]
    end

    subgraph UI["Streamlit + Plotly Frontend"]
        DASH["MX Tech Market Dashboard"]
        EXP["Job Explorer"]
        MATCH["PDF CV vs Job Matcher"]
    end

    GOB --> EXT
    ATS --> EXT
    REM --> EXT
    ADZ --> EXT
    EXT --> TRN --> SKL --> LOD --> DB
    DB --> ANL
    DB --> CV
    ANL --> DASH
    ANL --> EXP
    CV --> MATCH
```

---

## Key Features

- **Compliant Public-API ETL Pipeline:**
  - **Get on Board (`api/v0`)**: LATAM/Mexico tech jobs with seniority, remote modality, and monthly USD salary ranges.
  - **Public ATS Boards (Greenhouse & Lever)**: Official unauthenticated career-page JSON endpoints for major tech employers hiring in Mexico (configurable via [`companies_mx.yaml`](backend/app/pipeline/companies_mx.yaml)).
  - **Jobicy & Remotive**: Free public remote-job JSON feeds filtered for Mexico/LATAM eligibility.
  - **Adzuna MX (Optional)**: Free developer-tier API; gracefully skipped if keys are not configured.
  - **Idempotent Persistence**: Deduplicates by `(source, external_id)` and deterministic `content_hash`, normalizing salaries to gross monthly MXN and mapping 70+ tech skills.
- **Interactive Market Dashboard (Streamlit + Plotly):**
  - Filterable by Mexican tech hub (`CDMX`, `Guadalajara`, `Monterrey`, `Querétaro`, `Remoto MX`, etc.), work modality, seniority, and skill.
  - Charts for top technologies, median monthly MXN salary by city and seniority, modality split, and posting trends.
- **Privacy-First AI CV Analyzer (Gemini API Free Tier):**
  - Extracts PDF text strictly in memory via `pypdf` (max 5 MB, never stored on disk or in PostgreSQL).
  - Enforces structured JSON output with `google-genai` (`compatibility_score`, breakdown, matched/missing skills, and 3–5 concrete suggestions).
  - Includes a deterministic skill-matching fallback when `GEMINI_API_KEY` is unset or rate-limited.

---

## Quick Start (Docker Compose)

1. **Clone the repository and create your local `.env`:**
   ```bash
   git clone https://github.com/VictorMelendez4/empleotech-mx.git
   cd empleotech-mx
   cp .env.example .env
   ```
   *(Optional)* Add your free `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey) inside `.env`. **Never commit `.env` to Git.**

2. **Start PostgreSQL, FastAPI backend (with automatic Alembic migrations), and Streamlit frontend:**
   ```bash
   docker compose up --build -d
   ```

3. **Run the ETL pipeline to populate PostgreSQL:**
   ```bash
   # Live ingestion from public APIs (no API keys required):
   docker compose --profile etl run --rm etl

   # Or load the offline realistic Mexican tech demo dataset:
   docker compose --profile etl run --rm etl python -m app.pipeline.run --seed-demo
   ```

4. **Open the apps:**
   - **Interactive Dashboard & CV Analyzer:** `http://localhost:8501`
   - **FastAPI Swagger Docs:** `http://localhost:8000/docs`

---

## Development, Tests & Linting

```bash
# Install backend and frontend packages with dev tools
pip install -e "./backend[dev]"
pip install -e "./frontend[dev]"

# Run linter (Ruff)
ruff check backend frontend

# Run unit & API integration tests
pytest backend/tests
pytest frontend/tests
```

---

## Project Structure

```text
empleotech-mx/
├── .github/workflows/ci.yml        # Automated Ruff + pytest CI
├── backend/
│   ├── alembic/                    # PostgreSQL migrations
│   ├── app/
│   │   ├── api/routes/             # /health, /jobs, /analytics, /cv
│   │   ├── core/                   # Settings & logging
│   │   ├── db/                     # SQLAlchemy 2.0 ORM models & session
│   │   ├── pipeline/               # Public API extractors, transformers, loader, CLI
│   │   ├── schemas/                # Pydantic v2 schemas
│   │   ├── services/               # Analytics, PDF parser, Gemini CV analyzer
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── frontend/
│   ├── app.py                      # Multi-tab Streamlit UI
│   ├── api_client.py               # FastAPI HTTP client
│   ├── charts.py                   # Plotly figure builders
│   ├── tests/
│   ├── Dockerfile
│   └── pyproject.toml
├── docker-compose.yml
├── .env.example
├── Makefile
├── LICENSE
└── README.md
```

---

## Free Cloud Deployment Suggestions

- **PostgreSQL:** [Neon](https://neon.tech/) or [Supabase](https://supabase.com/) (free tier)
- **FastAPI Backend:** [Render](https://render.com/) or [Koyeb](https://www.koyeb.com/) (free web service)
- **Streamlit Frontend:** [Streamlit Community Cloud](https://streamlit.io/cloud) pointing `API_BASE_URL` to your deployed FastAPI URL
- **Scheduled ETL:** GitHub Actions cron workflow running `python -m app.pipeline.run` against your hosted PostgreSQL URL stored in GitHub Secrets

---

## License

MIT License — see [LICENSE](LICENSE) for details.
