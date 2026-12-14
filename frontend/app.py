import pandas as pd
import streamlit as st

from api_client import APIClientError, EmpleoTechAPIClient
from charts import (
    MODALITY_LABELS,
    SENIORITY_LABELS,
    build_modality_chart,
    build_salary_chart,
    build_score_gauge,
    build_top_skills_chart,
    build_trend_chart,
)

st.set_page_config(
    page_title="EmpleoTech MX — Mercado Tech México & Analizador de CV",
    page_icon="🇲🇽",
    layout="wide",
)

client = EmpleoTechAPIClient()

st.title("🇲🇽 EmpleoTech MX")
st.caption(
    "Inteligencia del mercado laboral tech en México (APIs públicas + PostgreSQL + FastAPI) "
    "y analizador de CV con IA (Gemini API)."
)

# --- Sidebar Filters ---
with st.sidebar:
    st.header("Filtros del mercado")
    try:
        health = client.get_health()
        filters = client.get_filters()
    except APIClientError as exc:
        st.error(f"No se pudo conectar con la API backend.\n\nDetalle: {exc}")
        st.info("Asegúrate de levantar los servicios con `docker compose up --build`.")
        st.stop()

    city_choice = st.selectbox("Ciudad / Hub", options=["Todas", *filters.get("cities", [])])
    modality_options = ["Todas", *filters.get("modalities", [])]
    modality_choice = st.selectbox(
        "Modalidad",
        options=modality_options,
        format_func=lambda m: "Todas" if m == "Todas" else MODALITY_LABELS.get(m, m),
    )
    seniority_options = ["Todos", *filters.get("seniorities", [])]
    seniority_choice = st.selectbox(
        "Nivel / Seniority",
        options=seniority_options,
        format_func=lambda s: "Todos" if s == "Todos" else SENIORITY_LABELS.get(s, s),
    )

    skill_map = {s["slug"]: s["name"] for s in filters.get("skills", [])}
    skill_options = ["Todas", *list(skill_map.keys())]
    skill_choice = st.selectbox(
        "Tecnología",
        options=skill_options,
        format_func=lambda s: "Todas" if s == "Todas" else skill_map.get(s, s),
    )

    st.divider()
    gemini_ready = health.get("gemini_configured", False)
    if gemini_ready:
        st.success("Gemini API configurada")
    else:
        st.warning("Gemini API sin key: el analizador usará el modo determinístico de respaldo.")

selected_city = None if city_choice == "Todas" else city_choice
selected_modality = None if modality_choice == "Todas" else modality_choice
selected_seniority = None if seniority_choice == "Todos" else seniority_choice
selected_skill = None if skill_choice == "Todas" else skill_choice

tab_dashboard, tab_jobs, tab_cv = st.tabs(
    ["📊 Tablero de Mercado", "💼 Explorador de Vacantes", "🤖 Analizador de CV con IA"]
)

# --- Tab 1: Market Dashboard ---
with tab_dashboard:
    try:
        overview = client.get_analytics_overview(
            city=selected_city,
            modality=selected_modality,
            seniority=selected_seniority,
            skill=selected_skill,
        )
    except APIClientError as exc:
        st.error(str(exc))
        st.stop()

    kpis = overview["kpis"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Vacantes activas", f"{kpis['total_jobs']:,}")
    c2.metric("% Remoto", f"{kpis['remote_share_pct']:.1f}%")
    median_sal = kpis.get("median_salary_mxn")
    c3.metric(
        "Mediana salarial (MXN/mes)",
        f"${median_sal:,.0f}" if median_sal else "N/D",
    )
    c4.metric("Tecnología #1", kpis.get("top_skill") or "N/D")

    if kpis["total_jobs"] == 0:
        st.info(
            "Aún no hay vacantes para estos filtros. Ejecuta el pipeline ETL con "
            "`make etl` o `make etl-demo`."
        )
    else:
        col_left, col_right = st.columns([3, 2])
        with col_left:
            st.plotly_chart(
                build_top_skills_chart(overview["top_skills"]),
                use_container_width=True,
            )
        with col_right:
            st.plotly_chart(
                build_modality_chart(overview["modality_breakdown"]),
                use_container_width=True,
            )

        col_sal_city, col_sal_sen = st.columns(2)
        with col_sal_city:
            if overview["salary_by_city"]:
                st.plotly_chart(
                    build_salary_chart(
                        overview["salary_by_city"],
                        "Mediana salarial por ciudad (MXN/mes)",
                    ),
                    use_container_width=True,
                )
            else:
                st.info("Sin datos salariales suficientes por ciudad para los filtros actuales.")

        with col_sal_sen:
            if overview["salary_by_seniority"]:
                st.plotly_chart(
                    build_salary_chart(
                        overview["salary_by_seniority"],
                        "Mediana salarial por nivel (MXN/mes)",
                        label_map=SENIORITY_LABELS,
                    ),
                    use_container_width=True,
                )
            else:
                st.info("Sin datos salariales suficientes por seniority para los filtros actuales.")

        if overview["posting_trend"]:
            st.plotly_chart(
                build_trend_chart(overview["posting_trend"]),
                use_container_width=True,
            )

# --- Tab 2: Jobs Explorer ---
with tab_jobs:
    search_query = st.text_input(
        "Buscar por puesto, empresa o palabra clave",
        placeholder="Ej. Python, Data Engineer, FastAPI, Bitso...",
    )
    jobs_resp = client.get_jobs(
        city=selected_city,
        modality=selected_modality,
        seniority=selected_seniority,
        skill=selected_skill,
        search=search_query or None,
        limit=100,
    )
    items = jobs_resp.get("items", [])
    st.caption(f"Mostrando {len(items)} de {jobs_resp.get('total', 0)} vacantes.")

    if items:
        table_rows = [
            {
                "Puesto": j["title"],
                "Empresa": j["company"],
                "Ciudad": j["city"],
                "Modalidad": MODALITY_LABELS.get(j["modality"], j["modality"]),
                "Nivel": SENIORITY_LABELS.get(j["seniority"], j["seniority"]),
                "Sueldo MXN/mes": (
                    f"${j['salary_min_mxn']:,.0f} - ${j['salary_max_mxn']:,.0f}"
                    if j.get("salary_min_mxn") and j.get("salary_max_mxn")
                    else "No publicado"
                ),
                "Skills": ", ".join(s["name"] for s in j.get("skills", [])[:6]),
                "Fuente": j["source"],
                "Enlace": j["apply_url"],
            }
            for j in items
        ]
        st.dataframe(
            pd.DataFrame(table_rows),
            use_container_width=True,
            hide_index=True,
            column_config={"Enlace": st.column_config.LinkColumn("Postularse")},
        )
    else:
        st.info("No se encontraron vacantes con esos criterios.")

# --- Tab 3: AI CV Analyzer ---
with tab_cv:
    st.subheader("Compara tu CV en PDF contra una vacante")
    st.write(
        "Tu PDF se procesa únicamente en memoria y "
        "**nunca se guarda en disco ni en base de datos**."
    )

    uploaded_pdf = st.file_uploader("Sube tu CV (.pdf, máx. 5 MB)", type=["pdf"])
    mode = st.radio(
        "¿Contra qué vacante quieres compararlo?",
        options=["Vacante de EmpleoTech MX", "Pegar descripción personalizada"],
        horizontal=True,
    )

    selected_job_id: str | None = None
    custom_title: str | None = None
    custom_desc: str | None = None

    if mode == "Vacante de EmpleoTech MX":
        all_jobs_resp = client.get_jobs(limit=100)
        job_list = all_jobs_resp.get("items", [])
        if job_list:
            job_labels = {j["id"]: f"{j['title']} — {j['company']} ({j['city']})" for j in job_list}
            selected_job_id = st.selectbox(
                "Selecciona una vacante",
                options=list(job_labels.keys()),
                format_func=lambda jid: job_labels[jid],
            )
        else:
            st.warning("No hay vacantes en la base de datos. Usa la opción de descripción manual.")
    else:
        custom_title = st.text_input("Título de la vacante", value="Senior Python Backend Engineer")
        custom_desc = st.text_area(
            "Descripción de la vacante",
            height=180,
            placeholder="Pega aquí los requisitos y responsabilidades de la vacante...",
        )

    lang = st.selectbox(
        "Idioma del reporte",
        options=["es", "en"],
        format_func=lambda x: "Español" if x == "es" else "English",
    )

    if st.button("Analizar compatibilidad", type="primary", disabled=uploaded_pdf is None):
        if uploaded_pdf is None:
            st.warning("Primero sube un archivo PDF.")
        else:
            with st.spinner("Analizando tu CV..."):
                try:
                    result = client.analyze_cv(
                        filename=uploaded_pdf.name,
                        pdf_bytes=uploaded_pdf.getvalue(),
                        job_id=selected_job_id,
                        custom_job_title=custom_title,
                        custom_job_description=custom_desc,
                        language=lang,
                    )
                except APIClientError as exc:
                    st.error(f"Error en el análisis: {exc}")
                else:
                    st.success(
                        f"Análisis completado ({result['analysis_mode']} · {result['model_used']})"
                    )
                    col_gauge, col_breakdown = st.columns([1, 1])
                    with col_gauge:
                        st.plotly_chart(
                            build_score_gauge(result["compatibility_score"]),
                            use_container_width=True,
                        )
                    with col_breakdown:
                        bd = result["score_breakdown"]
                        st.markdown("### Desglose")
                        st.progress(
                            bd["technical_skills"] / 100,
                            text=f"Skills técnicas: {bd['technical_skills']}/100",
                        )
                        st.progress(
                            bd["experience_alignment"] / 100,
                            text=f"Experiencia / Seniority: {bd['experience_alignment']}/100",
                        )
                        st.progress(
                            bd["role_fit"] / 100, text=f"Alineación al rol: {bd['role_fit']}/100"
                        )
                        st.info(result["summary"])

                    col_match, col_miss = st.columns(2)
                    with col_match:
                        st.markdown("### ✅ Habilidades encontradas")
                        if result["matched_skills"]:
                            st.write(", ".join(f"`{s}`" for s in result["matched_skills"]))
                        else:
                            st.caption("No se detectaron coincidencias directas.")

                    with col_miss:
                        st.markdown("### ⚠️ Habilidades faltantes")
                        if result["missing_skills"]:
                            for item in result["missing_skills"]:
                                badge = (
                                    "🔴 Must-have"
                                    if item["priority"] == "must_have"
                                    else "🟡 Nice-to-have"
                                )
                                st.markdown(f"- **{item['skill']}** ({badge}): {item['reason']}")
                        else:
                            st.caption("No se detectaron brechas críticas.")

                    st.markdown("### 💡 Sugerencias concretas de mejora")
                    for idx, suggestion in enumerate(result["concrete_suggestions"], start=1):
                        st.markdown(f"{idx}. {suggestion}")
