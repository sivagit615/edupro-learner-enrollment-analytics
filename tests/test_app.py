"""Automated tests for the EduPro data pipeline and Streamlit dashboard."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_PATH = PROJECT_ROOT / "app.py"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


def test_processed_outputs_exist_and_valid() -> None:
    integrated_path = PROCESSED_DIR / "edupro_integrated.csv"
    kpis_path = PROCESSED_DIR / "kpis_summary.csv"
    assert integrated_path.exists(), "edupro_integrated.csv missing; run data_pipeline.py"
    assert kpis_path.exists(), "kpis_summary.csv missing; run data_pipeline.py"

    df = pd.read_csv(integrated_path)
    assert len(df) == 10000
    assert df["UserID"].nunique() == 3000
    assert df["CourseID"].nunique() == 60


def test_app_initial_render_and_kpis() -> None:
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()

    assert not at.exception
    assert not at.error
    assert not at.warning

    filter_labels = [ms.label for ms in at.multiselect]
    assert filter_labels == [
        "Age Group",
        "Gender",
        "Course Category",
        "Course Level",
        "Course Type",
    ]

    tab_labels = [t.label for t in at.tabs]
    assert tab_labels == [
        "Executive Pulse",
        "Demographic Matrix",
        "Course & Skill Insights",
        "Learner Behavior",
    ]

    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Total Enrollments"] == "10,000"
    assert metrics["Unique Active Learners"] == "3,000"
    assert metrics["Avg Courses / Learner"] == "3.33"
    assert metrics["Top Category"] == "Data Science"
    assert "F: 50.8%" in metrics["Gender Split"]


def test_app_filters_and_segment_search() -> None:
    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()

    # Filter to Free courses only
    at.multiselect[4].select("Free").unselect("Paid").run()
    assert not at.exception
    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Total Enrollments"] == "6,403"
    assert metrics["Unique Active Learners"] == "2,359"

    # Search Top Active Segments table in Learner Behavior tab
    at.text_input[0].set_value("Data Science").run()
    assert not at.exception
    assert len(at.dataframe) == 1
    assert (at.dataframe[0].value["CourseCategory"] == "Data Science").all()

