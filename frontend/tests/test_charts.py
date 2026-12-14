from charts import (
    build_modality_chart,
    build_salary_chart,
    build_score_gauge,
    build_top_skills_chart,
    build_trend_chart,
)


def test_chart_builders_handle_populated_and_empty_inputs() -> None:
    assert build_top_skills_chart([]).data == ()
    fig_skills = build_top_skills_chart(
        [{"name": "Python", "category": "Language", "job_count": 12, "share_pct": 60.0}]
    )
    assert len(fig_skills.data) == 1

    fig_sal = build_salary_chart(
        [
            {
                "group": "CDMX",
                "job_count": 5,
                "min_mxn": 40000,
                "median_mxn": 65000,
                "max_mxn": 95000,
            }
        ],
        "Salarios por ciudad",
    )
    assert len(fig_sal.data) == 1

    fig_mod = build_modality_chart([{"modality": "remote", "job_count": 8, "share_pct": 80.0}])
    assert len(fig_mod.data) == 1

    fig_trend = build_trend_chart([{"date": "2026-12-10", "job_count": 4}])
    assert len(fig_trend.data) == 1

    fig_gauge = build_score_gauge(82)
    assert len(fig_gauge.data) == 1
