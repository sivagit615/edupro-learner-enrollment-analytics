"""EduPro Learner Demographics & Course Enrollment Behavior Dashboard.

Clean Civic-Education Editorial Light Theme built for Unified Mentor and
City of Toronto Parks, Forestry & Recreation descriptive learner intelligence.

Guardrails:
- Descriptive learner analytics only (demographics, enrollment counts,
  segment preferences, participation concentration). No predictive modeling
  or pricing/monetization logic.
- Real datasets are never mixed with synthetic placeholder rows without an
  explicit user toggle.
"""

from __future__ import annotations

import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data_pipeline import (
    AGE_BAND_ORDER,
    PROCESSED_DIR,
    RAW_DIR,
    SYNTHETIC_PROCESSED_DIR,
    clean_users,
    find_raw_file,
    find_raw_workbook,
    read_tabular_file,
)

st.set_page_config(
    page_title="EduPro Learner Intelligence | Civic-Education Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Civic-Education Editorial Light Palette
PALETTE = ["#0F766E", "#E05A47", "#D97706", "#2563EB", "#7C3AED"]
TEAL_AMBER_SCALE = [
    [0.0, "#F0FDFA"],
    [0.25, "#99F6E4"],
    [0.55, "#0F766E"],
    [0.82, "#F59E0B"],
    [1.0, "#B45309"],
]

# Custom Civic-Education Editorial CSS
st.markdown(
    """
    <style>
        /* Hide default Streamlit chrome clutter */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {
            background: rgba(248, 250, 252, 0.85);
            backdrop-filter: blur(6px);
        }

        /* Base canvas & typography */
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }
        .block-container {
            padding-top: 1.75rem;
            padding-bottom: 2.5rem;
            max-width: 1380px;
        }

        /* Collapsible Sidebar */
        section[data-testid="stSidebar"] {
            background-color: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        section[data-testid="stSidebar"] * {
            color: #0F172A;
        }

        /* Top Hero Banner */
        .hero-banner {
            background: linear-gradient(135deg, #FFFFFF 0%, #F0FDFA 100%);
            border: 1px solid #E2E8F0;
            border-left: 5px solid #0F766E;
            border-radius: 14px;
            padding: 20px 26px;
            margin-bottom: 1.15rem;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: center;
            gap: 16px;
        }
        .hero-eyebrow {
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.09em;
            color: #0F766E;
            margin-bottom: 4px;
        }
        .hero-title {
            font-size: 1.72rem;
            font-weight: 800;
            color: #0F172A;
            margin: 0;
            line-height: 1.2;
            letter-spacing: -0.02em;
        }
        .hero-subtitle {
            color: #475569;
            font-size: 0.94rem;
            margin-top: 6px;
            margin-bottom: 0;
        }

        /* Dataset Health Badge */
        .health-badge-group {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
        }
        .health-pill {
            background-color: #FFFFFF;
            border: 1px solid #CBD5E1;
            border-radius: 999px;
            padding: 6px 13px;
            font-size: 0.80rem;
            font-weight: 600;
            color: #0F172A;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .health-pill-teal {
            background-color: #CCFBF1;
            border: 1px solid #5EEAD4;
            color: #0F766E;
        }

        /* Horizontal Filter Bar Container */
        .filter-header {
            font-size: 0.76rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: #475569;
            margin-bottom: 0.35rem;
        }

        /* KPI Cards with 4px top accent bar (Deep Teal & Terracotta alternating) */
        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #0F766E;
            border-radius: 12px;
            padding: 15px 18px;
            box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stHorizontalBlock"] > div:nth-child(even) div[data-testid="stMetric"] {
            border-top: 4px solid #E05A47;
        }
        div[data-testid="stMetricLabel"] {
            color: #475569 !important;
            font-weight: 600 !important;
            font-size: 0.80rem !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        div[data-testid="stMetricValue"] {
            color: #0F172A !important;
            font-weight: 800 !important;
            font-size: 1.65rem !important;
        }
        div[data-testid="stMetricDelta"] {
            font-size: 0.78rem !important;
            font-weight: 600 !important;
        }

        /* Custom Pill-Style Tab Navigation */
        div[data-baseweb="tab-list"] {
            gap: 8px;
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 999px;
            padding: 6px;
            margin-top: 0.4rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
        }
        button[data-baseweb="tab"] {
            border-radius: 999px !important;
            padding: 8px 18px !important;
            font-weight: 600 !important;
            font-size: 0.88rem !important;
            color: #475569 !important;
            background-color: transparent !important;
            border: none !important;
            transition: all 0.15s ease;
        }
        button[data-baseweb="tab"]:hover {
            background-color: #F1F5F9 !important;
            color: #0F172A !important;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            background-color: #0F766E !important;
            color: #FFFFFF !important;
            box-shadow: 0 2px 6px rgba(15, 118, 110, 0.28);
        }
        div[data-baseweb="tab-highlight"] {
            display: none !important;
        }
        div[data-baseweb="tab-border"] {
            display: none !important;
        }

        /* Editorial Section Callout & Banners */
        .editorial-note {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #E05A47;
            border-radius: 10px;
            padding: 12px 16px;
            font-size: 0.88rem;
            color: #334155;
            margin-bottom: 1rem;
        }
        .synthetic-banner {
            background-color: #FEF3C7;
            border: 1px solid #F59E0B;
            border-left: 5px solid #D97706;
            color: #78350F;
            padding: 12px 16px;
            border-radius: 10px;
            font-weight: 600;
            margin-bottom: 1rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def apply_plotly_theme(fig: go.Figure, title: str = "") -> go.Figure:
    """Apply consistent Civic-Education Editorial styling to Plotly figures."""
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=15, color="#0F172A", family="Inter, sans-serif"),
            x=0.01,
        ),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0F172A", size=12, family="Inter, sans-serif"),
        margin=dict(l=36, r=24, t=52, b=36),
        legend=dict(
            bgcolor="rgba(255,255,255,0.94)",
            bordercolor="#E2E8F0",
            borderwidth=1,
            font=dict(color="#0F172A", size=11),
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )
    fig.update_xaxes(
        gridcolor="#F1F5F9",
        linecolor="#CBD5E1",
        tickfont=dict(color="#334155"),
        title_font=dict(color="#0F172A", size=12),
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
        linecolor="#CBD5E1",
        tickfont=dict(color="#334155"),
        title_font=dict(color="#0F172A", size=12),
    )
    return fig


@st.cache_data(show_spinner=False)
def load_real_users_only() -> pd.DataFrame | None:
    """Load real cleaned users if present in processed or raw folder."""
    cleaned_path = PROCESSED_DIR / "users_cleaned.csv"
    if cleaned_path.exists():
        return pd.read_csv(cleaned_path)
    raw_users = find_raw_file(RAW_DIR, "users")
    if raw_users is not None:
        users_df, _ = clean_users(read_tabular_file(raw_users))
        return users_df
    return None


@st.cache_data(show_spinner=False)
def load_integrated_bundle(use_synthetic: bool) -> dict:
    """Load either real processed outputs or isolated synthetic placeholder outputs."""
    base_dir = SYNTHETIC_PROCESSED_DIR if use_synthetic else PROCESSED_DIR
    integrated_path = base_dir / "edupro_integrated.csv"
    users_path = base_dir / "users_cleaned.csv"
    report_path = base_dir / "validation_report.json"

    if not integrated_path.exists():
        return {"available": False}

    df = pd.read_csv(integrated_path)
    df["AgeGroup"] = pd.Categorical(
        df["AgeGroup"], categories=AGE_BAND_ORDER, ordered=True
    )
    if "TransactionDate" in df.columns:
        df["TransactionDate"] = pd.to_datetime(df["TransactionDate"], errors="coerce")
    users_df = pd.read_csv(users_path) if users_path.exists() else None
    report = (
        json.loads(report_path.read_text(encoding="utf-8"))
        if report_path.exists()
        else {}
    )
    return {
        "available": True,
        "integrated": df,
        "users": users_df,
        "report": report,
        "is_synthetic": use_synthetic,
    }


def detect_missing_raw_files() -> list[str]:
    """Identify which required raw tables are absent from data/raw/."""
    if find_raw_workbook(RAW_DIR) is not None:
        return []
    missing = []
    if find_raw_file(RAW_DIR, "users") is None:
        missing.append("users.csv / users.tsv")
    if find_raw_file(RAW_DIR, "courses") is None:
        missing.append("courses.csv")
    if find_raw_file(RAW_DIR, "transactions") is None:
        missing.append("transactions.csv")
    return missing


def render_users_only_view(users_df: pd.DataFrame, missing_files: list[str]) -> None:
    """Display demographic overview of real Users when Courses/Transactions are missing."""
    st.warning(
        f"**Partial Dataset Mode:** Missing raw file(s) in `data/raw/`: "
        f"**{', '.join(missing_files)}**. Full `Users ↔ Transactions ↔ Courses` "
        f"enrollment analytics require all three tables."
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered Learners", f"{len(users_df):,}")
    c2.metric("Average Age", f"{users_df['Age'].mean():.1f} yrs")
    c3.metric("Age Range", f"{int(users_df['Age'].min())}–{int(users_df['Age'].max())}")
    c4.metric("Gender Categories", f"{users_df['Gender'].nunique()}")


def render_hero_banner(
    total_users: int,
    total_courses: int,
    total_enrollments: int,
    orphan_count: int,
) -> None:
    """Render top editorial banner with Dataset Health Badge."""
    integrity_label = (
        "100% Verified Keys" if orphan_count == 0 else f"{orphan_count} Orphan Rows"
    )
    st.markdown(
        f"""
        <div class="hero-banner">
            <div>
                <div class="hero-eyebrow">Civic-Education Descriptive Analytics</div>
                <h1 class="hero-title">EduPro Learner Demographics &amp; Enrollment Intelligence</h1>
                <p class="hero-subtitle">
                    Descriptive Learner Intelligence &bull; Toronto Gov &amp; Unified Mentor
                </p>
            </div>
            <div class="health-badge-group">
                <span class="health-pill">{total_users:,} Users</span>
                <span class="health-pill">{total_courses:,} Courses</span>
                <span class="health-pill">{total_enrollments:,} Enrollments</span>
                <span class="health-pill health-pill-teal">&#10003; {integrity_label}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    missing_raw = detect_missing_raw_files()
    real_bundle = load_integrated_bundle(use_synthetic=False)
    synthetic_available = (SYNTHETIC_PROCESSED_DIR / "edupro_integrated.csv").exists()

    # Collapsible Sidebar for Data Source & Audit Diagnostics
    with st.sidebar:
        st.subheader("Workspace & Data Source")
        use_synthetic = False
        if not real_bundle["available"] or missing_raw:
            if synthetic_available:
                use_synthetic = st.toggle(
                    "Preview Synthetic Placeholder Data",
                    value=False,
                    help=(
                        "Loads isolated synthetic placeholder records generated via "
                        "--generate-sample. Never mixed with real data."
                    ),
                )
            else:
                st.info(
                    "Place `EduPro Online Platform (1).xlsx` in `data/raw/` and run "
                    "`python src/data_pipeline.py`."
                )
        else:
            st.success("Active Source: `EduPro Online Platform (1).xlsx`")

    active_bundle = (
        load_integrated_bundle(use_synthetic=True) if use_synthetic else real_bundle
    )

    if not active_bundle["available"]:
        real_users = load_real_users_only()
        if real_users is not None:
            render_users_only_view(real_users, missing_raw)
        else:
            st.error(
                "No processed dataset found. Place `EduPro Online Platform (1).xlsx` "
                "inside `data/raw/` and run `python src/data_pipeline.py`."
            )
        return

    df = active_bundle["integrated"].copy()
    users_df = active_bundle["users"]
    report = active_bundle.get("report", {})

    total_users_all = len(users_df) if users_df is not None else int(df["UserID"].nunique())
    total_courses_all = int(
        report.get("courses_stats", {}).get("cleaned_rows", df["CourseID"].nunique())
    )
    total_enrollments_all = len(df)
    integrity_info = report.get("referential_integrity", {})
    orphan_count = int(
        integrity_info.get("orphan_user_transactions", 0)
        + integrity_info.get("orphan_course_transactions", 0)
    )

    with st.sidebar:
        st.markdown("---")
        st.markdown("**Pipeline Integrity Audit**")
        st.caption(f"Registered Users: {total_users_all:,}")
        st.caption(f"Catalog Courses: {total_courses_all:,}")
        st.caption(f"Valid Enrollments: {total_enrollments_all:,}")
        st.caption(f"Orphan Keys Dropped: {orphan_count:,}")
        st.markdown("---")
        st.caption(
            "Scope: Descriptive learner intelligence only. "
            "No predictive scoring or monetization modeling."
        )

    # Top Hero Banner
    render_hero_banner(
        total_users=total_users_all,
        total_courses=total_courses_all,
        total_enrollments=total_enrollments_all,
        orphan_count=orphan_count,
    )

    if active_bundle["is_synthetic"]:
        st.markdown(
            '<div class="synthetic-banner">'
            "SYNTHETIC PLACEHOLDER DATA ACTIVE — Generated via --generate-sample for layout "
            "verification only. Do not cite these numbers in research or policy reports."
            "</div>",
            unsafe_allow_html=True,
        )
    elif missing_raw:
        st.warning(
            f"Note: Raw file(s) missing in `data/raw/`: {', '.join(missing_raw)}. "
            "Showing last exported processed dataset."
        )

    # Horizontal Filter Bar (5 interactive filters)
    available_ages = [
        b for b in AGE_BAND_ORDER if b in df["AgeGroup"].astype(str).unique()
    ]
    genders = sorted(df["Gender"].dropna().unique().tolist())
    categories = sorted(df["CourseCategory"].dropna().unique().tolist())
    levels = sorted(df["CourseLevel"].dropna().unique().tolist())
    course_types = sorted(df["CourseType"].dropna().unique().tolist())

    st.markdown('<div class="filter-header">Interactive Cohort &amp; Catalog Filters</div>', unsafe_allow_html=True)
    f1, f2, f3, f4, f5 = st.columns(5)
    selected_ages = f1.multiselect(
        "Age Group",
        options=AGE_BAND_ORDER,
        default=available_ages if available_ages else AGE_BAND_ORDER,
    )
    selected_genders = f2.multiselect("Gender", options=genders, default=genders)
    selected_categories = f3.multiselect(
        "Course Category", options=categories, default=categories
    )
    selected_levels = f4.multiselect("Course Level", options=levels, default=levels)
    selected_types = f5.multiselect("Course Type", options=course_types, default=course_types)

    filtered = df[
        df["AgeGroup"].astype(str).isin(selected_ages)
        & df["Gender"].isin(selected_genders)
        & df["CourseCategory"].isin(selected_categories)
        & df["CourseLevel"].isin(selected_levels)
        & df["CourseType"].isin(selected_types)
    ].copy()

    if filtered.empty:
        st.warning(
            "No enrollment records match the selected filters. Adjust one or more filter controls above."
        )
        return

    # 4 Distinct Analytical Views
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Executive Pulse",
            "Demographic Matrix",
            "Course & Skill Insights",
            "Learner Behavior",
        ]
    )

    # ------------------------------------------------------------------
    # TAB 1: Executive Pulse (5 KPI Cards + Age/Gender Split + Monthly Trend)
    # ------------------------------------------------------------------
    with tab1:
        total_enrollments = len(filtered)
        active_learners = filtered["UserID"].nunique()
        avg_courses_active = total_enrollments / active_learners if active_learners else 0.0
        activation_rate = (active_learners / total_users_all * 100.0) if total_users_all else 0.0
        top_cat = filtered["CourseCategory"].value_counts().idxmax()
        gender_pcts = (filtered["Gender"].value_counts(normalize=True) * 100.0).round(1)
        gender_split_str = " / ".join(
            f"{g[0]}: {pct:.1f}%" for g, pct in gender_pcts.items()
        )

        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("Total Enrollments", f"{total_enrollments:,}")
        k2.metric(
            "Unique Active Learners",
            f"{active_learners:,}",
            f"{activation_rate:.1f}% of {total_users_all:,}",
        )
        k3.metric("Avg Courses / Learner", f"{avg_courses_active:.2f}")
        k4.metric("Top Category", str(top_cat))
        k5.metric("Gender Split", gender_split_str)

        st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)

        p_left, p_right = st.columns([1.15, 0.85])
        age_summary = (
            filtered["AgeGroup"]
            .astype(str)
            .value_counts()
            .reindex(AGE_BAND_ORDER, fill_value=0)
            .reset_index()
        )
        age_summary.columns = ["AgeGroup", "Enrollments"]
        age_summary["SharePct"] = (
            age_summary["Enrollments"] / total_enrollments * 100.0
        ).round(1)
        fig_age = px.bar(
            age_summary,
            x="AgeGroup",
            y="Enrollments",
            text=age_summary.apply(
                lambda r: f"{int(r['Enrollments']):,} ({r['SharePct']:.1f}%)"
                if r["Enrollments"] > 0
                else "0",
                axis=1,
            ),
            color_discrete_sequence=[PALETTE[0]],
        )
        fig_age.update_traces(textposition="outside", cliponaxis=False)
        fig_age.update_xaxes(title_text="Standardized Age Band")
        p_left.plotly_chart(
            apply_plotly_theme(fig_age, "Enrollments by Age Band (<18 to 45+)"),
            width="stretch",
        )

        gender_summary = filtered["Gender"].value_counts().reset_index()
        gender_summary.columns = ["Gender", "Enrollments"]
        fig_gender = px.pie(
            gender_summary,
            names="Gender",
            values="Enrollments",
            hole=0.55,
            color="Gender",
            color_discrete_sequence=[PALETTE[0], PALETTE[1], PALETTE[2]],
        )
        fig_gender.update_traces(
            textinfo="label+percent",
            textfont=dict(size=12, color="#0F172A"),
        )
        p_right.plotly_chart(
            apply_plotly_theme(fig_gender, "Gender Participation Ratio"),
            width="stretch",
        )

        # Monthly Enrollment Trend
        if "TransactionMonth" in filtered.columns:
            monthly = (
                filtered.groupby("TransactionMonth")
                .agg(
                    Enrollments=("TransactionID", "count"),
                    ActiveLearners=("UserID", "nunique"),
                )
                .reset_index()
                .sort_values("TransactionMonth")
            )
            fig_trend = go.Figure()
            fig_trend.add_trace(
                go.Scatter(
                    x=monthly["TransactionMonth"],
                    y=monthly["Enrollments"],
                    mode="lines+markers+text",
                    name="Monthly Enrollments",
                    line=dict(color=PALETTE[0], width=3),
                    marker=dict(size=8, color=PALETTE[1], line=dict(width=1.5, color="#FFFFFF")),
                    fill="tozeroy",
                    fillcolor="rgba(15, 118, 110, 0.08)",
                    text=monthly["Enrollments"],
                    textposition="top center",
                )
            )
            fig_trend.update_xaxes(title_text="Enrollment Month", type="category")
            fig_trend.update_yaxes(title_text="Enrollments", rangemode="tozero")
            st.plotly_chart(
                apply_plotly_theme(fig_trend, "Monthly Enrollment Trend (TransactionDate)"),
                width="stretch",
            )

    # ------------------------------------------------------------------
    # TAB 2: Demographic Matrix (Age x Category Heatmap + Gender x Level)
    # ------------------------------------------------------------------
    with tab2:
        ctrl_col, info_col = st.columns([1, 2])
        heatmap_mode = ctrl_col.radio(
            "Heatmap Display Mode",
            options=["Enrollment Count", "Row % Within Age Band"],
            horizontal=True,
        )
        info_col.markdown(
            '<div class="editorial-note">'
            "Compare subject affinity across age cohorts using the Teal-to-Amber intensity matrix, "
            "and examine instructional level balance across gender below."
            "</div>",
            unsafe_allow_html=True,
        )

        age_cat = (
            pd.crosstab(
                filtered["AgeGroup"].astype(str),
                filtered["CourseCategory"],
            )
            .reindex(AGE_BAND_ORDER, fill_value=0)
        )
        if heatmap_mode == "Row % Within Age Band":
            row_sums = age_cat.sum(axis=1).replace(0, 1)
            z_df = age_cat.div(row_sums, axis=0) * 100.0
            text_template = "%{z:.1f}%"
            colorbar_title = "Share (%)"
        else:
            z_df = age_cat
            text_template = "%{z:,}"
            colorbar_title = "Enrollments"

        fig_heat = go.Figure(
            data=go.Heatmap(
                z=z_df.values,
                x=z_df.columns.tolist(),
                y=z_df.index.tolist(),
                colorscale=TEAL_AMBER_SCALE,
                texttemplate=text_template,
                colorbar=dict(title=colorbar_title),
            )
        )
        fig_heat.update_yaxes(autorange="reversed", title_text="Age Group")
        fig_heat.update_xaxes(title_text="Course Category")
        st.plotly_chart(
            apply_plotly_theme(
                fig_heat, "Age Group × Course Category Enrollment Heatmap (Teal-to-Amber)"
            ),
            width="stretch",
        )

        m_left, m_right = st.columns(2)
        gender_lvl = (
            filtered.groupby(["CourseLevel", "Gender"])
            .size()
            .reset_index(name="Enrollments")
        )
        fig_g_lvl = px.bar(
            gender_lvl,
            x="CourseLevel",
            y="Enrollments",
            color="Gender",
            barmode="group",
            text="Enrollments",
            color_discrete_sequence=[PALETTE[0], PALETTE[1], PALETTE[2]],
        )
        fig_g_lvl.update_traces(textposition="outside")
        m_left.plotly_chart(
            apply_plotly_theme(fig_g_lvl, "Gender × Course Level Comparison"),
            width="stretch",
        )

        gender_cat = (
            filtered.groupby(["CourseCategory", "Gender"])
            .size()
            .reset_index(name="Enrollments")
        )
        fig_g_cat = px.bar(
            gender_cat,
            x="CourseCategory",
            y="Enrollments",
            color="Gender",
            barmode="group",
            color_discrete_sequence=[PALETTE[0], PALETTE[1], PALETTE[2]],
        )
        fig_g_cat.update_xaxes(tickangle=-30)
        m_right.plotly_chart(
            apply_plotly_theme(fig_g_cat, "Gender × Course Category Preference"),
            width="stretch",
        )

    # ------------------------------------------------------------------
    # TAB 3: Course & Skill Insights
    # ------------------------------------------------------------------
    with tab3:
        cat_counts = filtered["CourseCategory"].value_counts().reset_index()
        cat_counts.columns = ["CourseCategory", "Enrollments"]
        mean_cat = cat_counts["Enrollments"].mean() if not cat_counts.empty else 0.0
        cat_counts["PopularityIndex"] = (
            (cat_counts["Enrollments"] / mean_cat * 100.0).round(1) if mean_cat else 0.0
        )
        cat_counts["Tier"] = cat_counts["PopularityIndex"].apply(
            lambda x: "Above Average (>=100)" if x >= 100 else "Below Average (<100)"
        )

        top_cat_row = cat_counts.iloc[0]
        bot_cat_row = cat_counts.iloc[-1]
        st.markdown(
            f'<div class="editorial-note">'
            f"<strong>Category Spread:</strong> Top category is <strong>{top_cat_row['CourseCategory']}</strong> "
            f"({int(top_cat_row['Enrollments']):,} enrollments, Index {top_cat_row['PopularityIndex']:.1f}), "
            f"while lowest is <strong>{bot_cat_row['CourseCategory']}</strong> "
            f"({int(bot_cat_row['Enrollments']):,} enrollments, Index {bot_cat_row['PopularityIndex']:.1f})."
            f"</div>",
            unsafe_allow_html=True,
        )

        fig_cat_rank = px.bar(
            cat_counts.sort_values("Enrollments", ascending=True),
            x="Enrollments",
            y="CourseCategory",
            orientation="h",
            color="Tier",
            text=cat_counts.sort_values("Enrollments", ascending=True).apply(
                lambda r: f"{int(r['Enrollments']):,} (Idx {r['PopularityIndex']:.1f})",
                axis=1,
            ),
            color_discrete_map={
                "Above Average (>=100)": PALETTE[0],
                "Below Average (<100)": PALETTE[1],
            },
        )
        fig_cat_rank.update_traces(textposition="outside", cliponaxis=False)
        fig_cat_rank.add_vline(
            x=mean_cat,
            line_dash="dash",
            line_color="#475569",
            annotation_text=f"Mean ({mean_cat:.0f})",
        )
        st.plotly_chart(
            apply_plotly_theme(
                fig_cat_rank,
                "Top & Bottom Course Categories with Popularity Index (100 = Mean)",
            ),
            width="stretch",
        )

        c_left, c_right = st.columns(2)
        type_summary = filtered["CourseType"].value_counts().reset_index()
        type_summary.columns = ["CourseType", "Enrollments"]
        fig_type = px.pie(
            type_summary,
            names="CourseType",
            values="Enrollments",
            hole=0.52,
            color="CourseType",
            color_discrete_sequence=[PALETTE[0], PALETTE[2]],
        )
        fig_type.update_traces(
            textinfo="label+value+percent",
            textfont=dict(size=12, color="#0F172A"),
        )
        c_left.plotly_chart(
            apply_plotly_theme(fig_type, "Free vs. Paid (CourseType) Breakdown"),
            width="stretch",
        )

        level_summary = filtered["CourseLevel"].value_counts().reset_index()
        level_summary.columns = ["CourseLevel", "Enrollments"]
        fig_lvl = px.bar(
            level_summary,
            x="CourseLevel",
            y="Enrollments",
            text="Enrollments",
            color="CourseLevel",
            color_discrete_sequence=[PALETTE[0], PALETTE[1], PALETTE[3]],
        )
        fig_lvl.update_traces(textposition="outside", showlegend=False)
        c_right.plotly_chart(
            apply_plotly_theme(fig_lvl, "Level Preference Distribution"),
            width="stretch",
        )

    # ------------------------------------------------------------------
    # TAB 4: Learner Behavior & Searchable Top Active Segments Table
    # ------------------------------------------------------------------
    with tab4:
        user_course_counts = filtered.groupby("UserID")["CourseID"].count()
        active_cnt = len(user_course_counts)
        top_n = max(1, int(round(active_cnt * 0.10)))
        top_10_share = (
            user_course_counts.sort_values(ascending=False).head(top_n).sum()
            / len(filtered)
            * 100.0
            if len(filtered)
            else 0.0
        )

        st.markdown(
            f'<div class="editorial-note">'
            f"<strong>Concentration Highlight:</strong> Across {active_cnt:,} active learners in the current slice, "
            f"the <strong>Top 10% ({top_n:,} learners)</strong> account for <strong>{top_10_share:.1f}%</strong> "
            f"of total enrollments."
            f"</div>",
            unsafe_allow_html=True,
        )

        b_left, b_right = st.columns(2)
        course_dist = (
            user_course_counts.value_counts().sort_index().reset_index()
        )
        course_dist.columns = ["CoursesTaken", "Learners"]
        course_dist["CoursesTaken"] = course_dist["CoursesTaken"].astype(str)
        fig_dist = px.bar(
            course_dist,
            x="CoursesTaken",
            y="Learners",
            text="Learners",
            color_discrete_sequence=[PALETTE[0]],
        )
        fig_dist.update_traces(textposition="outside")
        fig_dist.update_xaxes(title_text="Courses Taken per Learner")
        fig_dist.update_yaxes(title_text="Unique Learners")
        b_left.plotly_chart(
            apply_plotly_theme(fig_dist, "Distribution of Courses Taken per Learner"),
            width="stretch",
        )

        conc_df = pd.DataFrame(
            {
                "EngagementTier": ["1 Course", "2–3 Courses", "4+ Courses"],
                "ActiveLearners": [
                    int((user_course_counts == 1).sum()),
                    int(((user_course_counts >= 2) & (user_course_counts <= 3)).sum()),
                    int((user_course_counts >= 4).sum()),
                ],
            }
        )
        fig_conc = px.bar(
            conc_df,
            x="EngagementTier",
            y="ActiveLearners",
            text="ActiveLearners",
            color="EngagementTier",
            color_discrete_sequence=[PALETTE[3], PALETTE[2], PALETTE[1]],
        )
        fig_conc.update_traces(textposition="outside", showlegend=False)
        b_right.plotly_chart(
            apply_plotly_theme(fig_conc, "Active User Concentration Tiers"),
            width="stretch",
        )

        # Searchable & Downloadable Top Active Segments Table
        st.subheader("Top Active Segments (Searchable & Downloadable)")
        segments = (
            filtered.groupby(
                ["AgeGroup", "Gender", "CourseCategory", "CourseLevel", "CourseType"],
                observed=True,
            )
            .agg(
                Enrollments=("TransactionID", "count"),
                UniqueLearners=("UserID", "nunique"),
            )
            .reset_index()
            .sort_values("Enrollments", ascending=False)
        )
        segments["AvgCoursesPerLearner"] = (
            segments["Enrollments"] / segments["UniqueLearners"].replace(0, float("nan"))
        ).fillna(0.0).round(2)
        segments["SharePct"] = (segments["Enrollments"] / len(filtered) * 100.0).round(2)

        s_col, dl_col = st.columns([2.5, 1])
        search_query = s_col.text_input(
            "Search segments (e.g., Data Science, Female, 26–35, Free, Beginner)",
            value="",
        ).strip()
        if search_query:
            mask = segments.astype(str).apply(
                lambda col: col.str.contains(search_query, case=False, na=False)
            ).any(axis=1)
            display_segments = segments[mask]
        else:
            display_segments = segments

        dl_col.markdown("<div style='height: 1.7rem;'></div>", unsafe_allow_html=True)
        dl_col.download_button(
            label="Download Segments CSV",
            data=display_segments.to_csv(index=False).encode("utf-8"),
            file_name="edupro_top_active_segments.csv",
            mime="text/csv",
            width="stretch",
        )
        st.dataframe(display_segments, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
