import re

from app.pipeline.schemas import SkillMatch

# Curated Mexican tech market taxonomy: (slug, display_name, category, regex_pattern)
SKILL_CATALOG: list[tuple[str, str, str, str]] = [
    # Languages
    ("python", "Python", "Language", r"\bpython\b"),
    ("javascript", "JavaScript", "Language", r"\b(javascript|js|ecmascript)\b"),
    ("typescript", "TypeScript", "Language", r"\b(typescript|ts)\b"),
    ("java", "Java", "Language", r"\bjava\b(?!\s*script)"),
    ("csharp", "C#", "Language", r"(?<!\w)c#(?!\w)|\bcsharp\b"),
    ("cpp", "C++", "Language", r"(?<!\w)c\+\+(?!\w)"),
    ("go", "Go", "Language", r"\b(golang|go\s+developer|go\s+engineer)\b"),
    ("rust", "Rust", "Language", r"\brust\b"),
    ("php", "PHP", "Language", r"\bphp\b"),
    ("ruby", "Ruby", "Language", r"\bruby\b"),
    ("kotlin", "Kotlin", "Language", r"\bkotlin\b"),
    ("swift", "Swift", "Language", r"\bswift\b"),
    ("scala", "Scala", "Language", r"\bscala\b"),
    ("sql", "SQL", "Language", r"\bsql\b"),
    # Frontend
    ("react", "React", "Frontend", r"\b(react|reactjs|react\.js)\b"),
    ("nextjs", "Next.js", "Frontend", r"\b(next\.?js|nextjs)\b"),
    ("angular", "Angular", "Frontend", r"\bangular\b"),
    ("vue", "Vue.js", "Frontend", r"\b(vue|vuejs|vue\.js)\b"),
    ("svelte", "Svelte", "Frontend", r"\bsvelte\b"),
    ("tailwind", "Tailwind CSS", "Frontend", r"\btailwind(\s*css)?\b"),
    ("html-css", "HTML/CSS", "Frontend", r"\b(html5?|css3?)\b"),
    # Backend
    ("nodejs", "Node.js", "Backend", r"\b(node\.?js|nodejs)\b"),
    ("fastapi", "FastAPI", "Backend", r"\bfastapi\b"),
    ("django", "Django", "Backend", r"\bdjango\b"),
    ("flask", "Flask", "Backend", r"\bflask\b"),
    ("spring-boot", "Spring Boot", "Backend", r"\bspring\s*boot\b"),
    ("dotnet", ".NET", "Backend", r"(?<!\w)\.net\b|\bdotnet\b|\basp\.net\b"),
    ("nestjs", "NestJS", "Backend", r"\bnest\.?js\b"),
    ("express", "Express.js", "Backend", r"\bexpress\.?js\b"),
    ("laravel", "Laravel", "Backend", r"\blaravel\b"),
    ("rails", "Ruby on Rails", "Backend", r"\b(ruby on rails|rails)\b"),
    ("graphql", "GraphQL", "Backend", r"\bgraphql\b"),
    ("rest-api", "REST APIs", "Backend", r"\b(rest\s*api|restful)\b"),
    # Databases
    ("postgresql", "PostgreSQL", "Database", r"\b(postgres|postgresql)\b"),
    ("mysql", "MySQL", "Database", r"\bmysql\b"),
    ("mongodb", "MongoDB", "Database", r"\bmongodb\b"),
    ("redis", "Redis", "Database", r"\bredis\b"),
    ("elasticsearch", "Elasticsearch", "Database", r"\belasticsearch\b"),
    ("snowflake", "Snowflake", "Database", r"\bsnowflake\b"),
    ("bigquery", "BigQuery", "Database", r"\bbigquery\b"),
    ("dynamodb", "DynamoDB", "Database", r"\bdynamodb\b"),
    ("sql-server", "SQL Server", "Database", r"\b(sql\s*server|mssql)\b"),
    # Cloud & DevOps
    ("aws", "AWS", "Cloud & DevOps", r"\b(aws|amazon web services)\b"),
    ("gcp", "GCP", "Cloud & DevOps", r"\b(gcp|google cloud)\b"),
    ("azure", "Azure", "Cloud & DevOps", r"\bazure\b"),
    ("docker", "Docker", "Cloud & DevOps", r"\bdocker\b"),
    ("kubernetes", "Kubernetes", "Cloud & DevOps", r"\b(kubernetes|k8s)\b"),
    ("terraform", "Terraform", "Cloud & DevOps", r"\bterraform\b"),
    ("github-actions", "GitHub Actions", "Cloud & DevOps", r"\bgithub\s*actions\b"),
    ("ci-cd", "CI/CD", "Cloud & DevOps", r"\bci\s*/\s*cd\b"),
    ("linux", "Linux", "Cloud & DevOps", r"\blinux\b"),
    ("git", "Git", "Cloud & DevOps", r"\bgit\b"),
    # Data & AI
    ("pandas", "Pandas", "Data & AI", r"\bpandas\b"),
    ("spark", "Apache Spark", "Data & AI", r"\b(pyspark|apache\s*spark|spark)\b"),
    ("airflow", "Apache Airflow", "Data & AI", r"\bairflow\b"),
    ("dbt", "dbt", "Data & AI", r"\bdbt\b"),
    ("kafka", "Kafka", "Data & AI", r"\bkafka\b"),
    ("pytorch", "PyTorch", "Data & AI", r"\bpytorch\b"),
    ("tensorflow", "TensorFlow", "Data & AI", r"\btensorflow\b"),
    ("scikit-learn", "scikit-learn", "Data & AI", r"\b(scikit-learn|sklearn)\b"),
    ("llm-genai", "LLMs / GenAI", "Data & AI", r"\b(llm|llms|genai|generative ai|langchain|rag)\b"),
    ("power-bi", "Power BI", "Data & AI", r"\bpower\s*bi\b"),
    ("tableau", "Tableau", "Data & AI", r"\btableau\b"),
    # Mobile & Testing
    ("react-native", "React Native", "Mobile", r"\breact\s*native\b"),
    ("flutter", "Flutter", "Mobile", r"\bflutter\b"),
    ("android", "Android", "Mobile", r"\bandroid\b"),
    ("ios", "iOS", "Mobile", r"\bios\b"),
    ("pytest", "pytest", "Testing", r"\bpytest\b"),
    ("playwright", "Playwright", "Testing", r"\bplaywright\b"),
    ("cypress", "Cypress", "Testing", r"\bcypress\b"),
    ("selenium", "Selenium", "Testing", r"\bselenium\b"),
]

_COMPILED_SKILLS: list[tuple[SkillMatch, re.Pattern[str]]] = [
    (SkillMatch(slug=slug, name=name, category=cat), re.compile(pattern, re.IGNORECASE))
    for slug, name, cat, pattern in SKILL_CATALOG
]


def extract_skills(text: str, extra_tags: list[str] | None = None) -> list[SkillMatch]:
    """Extract canonical tech skills from job title, description, and source tags."""
    haystack = text or ""
    if extra_tags:
        haystack = f"{haystack}\n{' '.join(extra_tags)}"

    found: dict[str, SkillMatch] = {}
    for skill, pattern in _COMPILED_SKILLS:
        if pattern.search(haystack):
            found[skill.slug] = skill

    # Handle bare "Go" tag when explicitly provided by source tags
    if extra_tags and any(tag.strip().lower() == "go" for tag in extra_tags):
        found["go"] = SkillMatch(slug="go", name="Go", category="Language")

    return list(found.values())
