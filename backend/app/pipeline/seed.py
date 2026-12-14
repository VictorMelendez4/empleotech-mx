from datetime import UTC, datetime, timedelta

from app.pipeline.schemas import RawJob


def build_demo_raw_jobs() -> list[RawJob]:
    """Generate realistic Mexican tech market sample postings for offline demos and tests."""
    now = datetime.now(UTC)
    return [
        RawJob(
            source="demo_seed",
            external_id="mx-001",
            title="Senior Python Backend Engineer",
            company="Bitso",
            apply_url="https://bitso.com/careers",
            description=(
                "Build high-throughput crypto payment APIs using Python, FastAPI, PostgreSQL, "
                "Redis, Docker, Kubernetes, and AWS. Experience with CI/CD and pytest required."
            ),
            location_raw="CDMX, Mexico",
            modality_raw="remote",
            seniority_raw="senior",
            salary_min_raw=85000,
            salary_max_raw=115000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=1),
            tags=["python", "fastapi", "postgresql", "aws"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-002",
            title="Data Engineer (Mid-Level)",
            company="Kavak",
            apply_url="https://kavak.com/careers",
            description=(
                "Design scalable ETL pipelines with Python, SQL, Apache Airflow, dbt, Snowflake, "
                "Apache Spark, and AWS. Strong data modeling skills."
            ),
            location_raw="Ciudad de México",
            modality_raw="hybrid",
            seniority_raw="mid",
            salary_min_raw=55000,
            salary_max_raw=75000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=2),
            tags=["python", "sql", "airflow", "dbt", "snowflake"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-003",
            title="Full Stack TypeScript Developer",
            company="Clip",
            apply_url="https://clip.mx/careers",
            description=(
                "Develop merchant dashboards and payment services with TypeScript, React, Next.js, "
                "Node.js, PostgreSQL, Tailwind CSS, and Docker."
            ),
            location_raw="Guadalajara, Jalisco",
            modality_raw="hybrid",
            seniority_raw="mid",
            salary_min_raw=50000,
            salary_max_raw=68000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=3),
            tags=["typescript", "react", "nodejs", "postgresql"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-004",
            title="Junior Frontend Developer (React)",
            company="Konfío",
            apply_url="https://konfio.mx/careers",
            description=(
                "Join our fintech product team building accessible interfaces with React, "
                "JavaScript, TypeScript, HTML5, CSS3, Git, and REST APIs."
            ),
            location_raw="CDMX",
            modality_raw="hybrid",
            seniority_raw="junior",
            salary_min_raw=26000,
            salary_max_raw=36000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=4),
            tags=["react", "javascript", "typescript"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-005",
            title="Senior DevOps / Cloud Engineer",
            company="Nu (Nubank)",
            apply_url="https://nubank.com.br/careers",
            description=(
                "Own cloud infrastructure using Terraform, AWS, Kubernetes, Docker, Linux, "
                "GitHub Actions, Python, and observability stacks."
            ),
            location_raw="Monterrey, Nuevo León",
            modality_raw="remote",
            seniority_raw="senior",
            salary_min_raw=4800,
            salary_max_raw=6200,
            currency_raw="USD",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=2),
            tags=["aws", "kubernetes", "terraform", "docker"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-006",
            title="Machine Learning / GenAI Engineer",
            company="Clara",
            apply_url="https://clara.com/careers",
            description=(
                "Build production LLM and RAG assistants using Python, FastAPI, PyTorch, "
                "scikit-learn, PostgreSQL, Docker, and GCP."
            ),
            location_raw="Remoto MX",
            modality_raw="remote",
            seniority_raw="senior",
            salary_min_raw=90000,
            salary_max_raw=130000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=1),
            tags=["python", "llm", "pytorch", "gcp"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-007",
            title="Backend Java / Spring Boot Developer",
            company="Kueski",
            apply_url="https://kueski.com/careers",
            description=(
                "Develop lending microservices with Java, Spring Boot, Kafka, PostgreSQL, "
                "Docker, and AWS. Strong unit testing culture."
            ),
            location_raw="Guadalajara",
            modality_raw="remote",
            seniority_raw="mid",
            salary_min_raw=52000,
            salary_max_raw=72000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=5),
            tags=["java", "spring-boot", "kafka", "aws"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-008",
            title="BI & Data Analyst (SQL / Power BI)",
            company="Stori",
            apply_url="https://storicard.com/careers",
            description=(
                "Analyze credit risk and growth KPIs using SQL, Python, Pandas, Power BI, "
                "BigQuery, and Tableau."
            ),
            location_raw="CDMX",
            modality_raw="onsite",
            seniority_raw="junior",
            salary_min_raw=28000,
            salary_max_raw=40000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=6),
            tags=["sql", "python", "power-bi", "bigquery"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-009",
            title="Tech Lead Full Stack (Python + React)",
            company="Clip",
            apply_url="https://clip.mx/careers",
            description=(
                "Lead an engineering squad building financial products with Python, Django, "
                "React, TypeScript, PostgreSQL, Redis, AWS, and CI/CD."
            ),
            location_raw="Querétaro, Querétaro",
            modality_raw="hybrid",
            seniority_raw="lead",
            salary_min_raw=105000,
            salary_max_raw=145000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=3),
            tags=["python", "django", "react", "aws"],
        ),
        RawJob(
            source="demo_seed",
            external_id="mx-010",
            title="QA Automation Engineer (Playwright / Python)",
            company="Bitso",
            apply_url="https://bitso.com/careers",
            description=(
                "Automate E2E and API test suites with Playwright, Python, pytest, TypeScript, "
                "Docker, and GitHub Actions."
            ),
            location_raw="Monterrey",
            modality_raw="onsite",
            seniority_raw="mid",
            salary_min_raw=42000,
            salary_max_raw=58000,
            currency_raw="MXN",
            salary_period_raw="monthly",
            published_at=now - timedelta(days=7),
            tags=["playwright", "python", "pytest", "docker"],
        ),
    ]
