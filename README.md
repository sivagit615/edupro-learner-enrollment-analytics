# EduPro Learner Demographics & Course Enrollment Behavior Analysis

[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20Dashboard-0F766E?logo=streamlit&logoColor=white)](https://edupro-learner-enrollment-analytics.streamlit.app)
[![Analytical Scope](https://img.shields.io/badge/Scope-Descriptive%20Learner%20Intelligence-E05A47)](#analytical-scope--guardrails)

An end-to-end descriptive learner analytics pipeline and interactive **Civic-Education Editorial** Streamlit dashboard built for **Unified Mentor** and **City of Toronto — Parks, Forestry & Recreation (PFR)** program planning. The workspace integrates `Users`, `Courses`, and `Transactions` tables from `data/raw/EduPro Online Platform (1).xlsx` to analyze demographic reach, category demand, instructional level preferences, and learner participation concentration.

**Live App URL:** https://edupro-learner-enrollment-analytics.streamlit.app

---

## Key Insights

- **Platform Scale & Activation:** **3,000** registered learners, **60** catalog courses (across 12 categories), and **10,000** verified enrollments (**100.0%** learner activation; **0** orphan keys or dropped rows).
- **Engagement Depth:** Average **3.33** courses per learner (median **1.0**, max **16.0**), driven by a bimodal distribution where **54.00%** (1,620 learners) take 1 course while the **Top 10%** of active learners account for **42.34%** of total enrollments.
- **Age-Band Distribution:** Concentrates in ages 15–35 — **26–35** (**47.99%**, 4,799 enrollments), **18–25** (**37.32%**, 3,732 enrollments), and **<18** (**14.69%**, 1,469 enrollments), with **0.00%** in `36–45` and `45+`.
- **Gender Participation Ratio:** Near-parity at **50.78% Female** (5,078 enrollments; 1,520 learners) vs. **49.22% Male** (4,922 enrollments; 1,480 learners).
- **Top Category:** **Data Science** leads with **9.16%** share (916 enrollments; Category Popularity Index **109.92**), followed by **Finance** (8.64%) and **Web Development** (8.44%).
- **Course Type Split (Free vs. Paid):** **64.03% Free** (6,403 enrollments across 38 courses) vs. **35.97% Paid** (3,597 enrollments across 22 courses).
- **Skill Level Preference:** **Beginner** (**35.73%**, 3,573), **Advanced** (**34.75%**, 3,475), and **Intermediate** (**29.52%**, 2,952).

---

## Project Structure

```text
edupro-learner-analytics/
├── .streamlit/
│   └── config.toml                 # Civic-Education Editorial light theme & browser config
├── data/
│   ├── raw/
│   │   └── EduPro Online Platform (1).xlsx
│   └── processed/
│       ├── edupro_integrated.csv   # Merged Transactions <-> Users <-> Courses (10,000 rows)
│       ├── kpis_summary.csv        # Standardized descriptive KPI table
│       ├── users_cleaned.csv       # Cleaned learner roster (3,000 rows)
│       └── validation_report.json  # Deduplication & foreign-key integrity audit
├── reports/
│   ├── executive_summary_gov.md    # Stakeholder briefing for Toronto PFR & Unified Mentor
│   ├── research_paper.md           # Complete descriptive learner intelligence research paper
│   └── research_paper_outline.md   # Structured research outline with empirical findings
├── src/
│   └── data_pipeline.py            # Ingestion, integrity validation, age banding & KPI export
├── tests/
│   └── test_app.py                 # Automated pipeline output & Streamlit AppTest suite
├── app.py                          # Interactive Streamlit dashboard (4 editorial tabs)
├── requirements.txt                # Python dependencies
└── README.md
```

---

## Quick Start (PowerShell)

Run the following commands from `E:\edupro-learner-analytics`:

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the data pipeline to validate and export processed datasets
python src/data_pipeline.py

# 4. Launch the interactive Streamlit dashboard
streamlit run app.py
```

To run the automated test suite:

```powershell
pytest tests/test_app.py -v
```

---

## Analytical Scope & Guardrails

- **Descriptive Learner Intelligence Only:** Focuses exclusively on demographic representation, enrollment volume, category affinity, skill-level mix, and multi-course participation concentration—without predictive scoring or monetization/pricing analysis.
- **Dashboard Views:** Organized into four interactive views (**Executive Pulse**, **Demographic Matrix**, **Course & Skill Insights**, and **Learner Behavior**) with horizontal filters for **Age Group**, **Gender**, **Course Category**, **Course Level**, and **Course Type**.

