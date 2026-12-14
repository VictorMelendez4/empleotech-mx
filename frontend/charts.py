from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

MODALITY_LABELS = {
    "remote": "Remoto",
    "hybrid": "Híbrido",
    "onsite": "Presencial",
    "unknown": "No especificado",
}

SENIORITY_LABELS = {
    "intern": "Intern / Becario",
    "junior": "Junior",
    "mid": "Mid / Semi-Senior",
    "senior": "Senior",
    "lead": "Lead / Staff",
    "unspecified": "No especificado",
}


def build_top_skills_chart(top_skills: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(top_skills)
    if df.empty:
        return go.Figure()
    df = df.sort_values("job_count", ascending=True)
    fig = px.bar(
        df,
        x="job_count",
        y="name",
        color="category",
        orientation="h",
        text="share_pct",
        labels={
            "job_count": "Vacantes",
            "name": "Tecnología",
            "category": "Categoría",
        },
        title="Tecnologías más demandadas",
    )
    fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    fig.update_layout(height=420, margin=dict(l=10, r=30, t=50, b=20))
    return fig


def build_salary_chart(
    rows: list[dict[str, Any]],
    title: str,
    label_map: dict[str, str] | None = None,
) -> go.Figure:
    df = pd.DataFrame(rows)
    if df.empty:
        return go.Figure()
    if label_map:
        df["group"] = df["group"].map(lambda x: label_map.get(x, x))
    df = df.sort_values("median_mxn", ascending=True)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=df["group"],
            x=df["median_mxn"],
            orientation="h",
            name="Mediana MXN/mes",
            marker_color="#2563EB",
            text=df["median_mxn"].map(lambda v: f"${v:,.0f} MXN"),
            textposition="outside",
            customdata=df[["min_mxn", "max_mxn", "job_count"]],
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Mediana: $%{x:,.0f} MXN/mes<br>"
                "Mínimo: $%{customdata[0]:,.0f} MXN<br>"
                "Máximo: $%{customdata[1]:,.0f} MXN<br>"
                "Vacantes con sueldo: %{customdata[2]}<extra></extra>"
            ),
        )
    )
    fig.update_layout(
        title=title,
        xaxis_title="MXN mensuales (bruto estimado)",
        height=380,
        margin=dict(l=10, r=60, t=50, b=20),
    )
    return fig


def build_modality_chart(modality_rows: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(modality_rows)
    if df.empty:
        return go.Figure()
    df["label"] = df["modality"].map(lambda m: MODALITY_LABELS.get(m, m))
    fig = px.pie(
        df,
        names="label",
        values="job_count",
        hole=0.45,
        title="Distribución por modalidad",
    )
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=50, b=20))
    return fig


def build_trend_chart(trend_rows: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(trend_rows)
    if df.empty:
        return go.Figure()
    fig = px.area(
        df,
        x="date",
        y="job_count",
        markers=True,
        labels={"date": "Fecha", "job_count": "Vacantes publicadas"},
        title="Tendencia de publicación de vacantes",
    )
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=50, b=20))
    return fig


def build_score_gauge(score: int) -> go.Figure:
    color = "#16A34A" if score >= 75 else "#D97706" if score >= 50 else "#DC2626"
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=score,
            number={"suffix": "/100"},
            title={"text": "Compatibilidad CV vs Vacante"},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "steps": [
                    {"range": [0, 50], "color": "#FEE2E2"},
                    {"range": [50, 75], "color": "#FEF3C7"},
                    {"range": [75, 100], "color": "#DCFCE7"},
                ],
            },
        )
    )
    fig.update_layout(height=270, margin=dict(l=20, r=20, t=40, b=10))
    return fig
