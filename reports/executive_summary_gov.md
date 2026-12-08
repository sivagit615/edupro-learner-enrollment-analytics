# Executive Summary: EduPro Learner Demographics & Course Enrollment Insights

**Prepared For:** City of Toronto — Parks, Forestry & Recreation (PFR) & Unified Mentor Program Leadership  
**Purpose:** Descriptive Learner Intelligence for Program Planning, Equitable Access, and Course Capacity Alignment  
**Data Foundation:** `data/raw/EduPro Online Platform (1).xlsx` (`Users`: 3,000 rows, `Courses`: 60 rows, `Transactions`: 10,000 rows) integrated into `data/processed/edupro_integrated.csv` and `data/processed/kpis_summary.csv`

---

## 1. Strategic Overview
As municipal recreation, environmental stewardship, and youth workforce programs expand digital learning delivery, program planners require clear visibility into **who** is enrolling, **which** course categories and skill levels attract demand, and **how** participation is distributed across learners. This workspace establishes a reproducible, audited data pipeline (`src/data_pipeline.py`) and an interactive high-contrast analytics dashboard (`app.py`) strictly focused on descriptive demographic and behavioral metrics—free of predictive modeling or commercial pricing assumptions.

---

## 2. Core Key Performance Indicators (Empirical Snapshot)

| KPI | Observed Value (`kpis_summary.csv`) | Governance Relevance |
| :--- | :--- | :--- |
| **Total Registered Learners** | **3,000** (`U00001`–`U03000`, Ages 15–35) | Baseline community reach in current roster |
| **Active Enrolled Learners & Activation Rate** | **3,000** (**100.0%** activation; 0 unenrolled) | Full conversion from registration to participation |
| **Total Enrollments & Avg Courses / Learner** | **10,000** enrollments (**3.33** courses/learner) | Strong overall curriculum demand and repeat engagement |
| **Age-Band Distribution (`<18` to `45+`)** | `26–35`: **4,799** (47.99%, 1,446 learners)<br>`18–25`: **3,732** (37.32%, 1,121 learners)<br>`<18`: **1,469** (14.69%, 433 learners)<br>`36–45` & `45+`: **0** (0.00%) | Core demand sits in young adults and youth; 36+ cohorts remain unrepresented |
| **Gender Participation Ratio** | Female: **5,078** (**50.78%**, 1,520 learners)<br>Male: **4,922** (**49.22%**, 1,480 learners)<br>Ratio: **1.03 : 1** (F:M) | Near-parity participation across the platform |
| **Top Categories (Popularity Index, 100 = Avg)** | **Data Science**: **916** (9.16%, Index **109.92**)<br>**Finance**: **864** (8.64%, Index **103.68**)<br>**Web Development**: **844** (8.44%, Index **101.28**)<br>Lowest: Marketing & Programming (**806** each, Index **96.72**) | Broad demand across all 12 categories with Data Science leading |
| **Level Preference Distribution** | Beginner: **3,573** (**35.73%**)<br>Advanced: **3,475** (**34.75%**)<br>Intermediate: **2,952** (**29.52%**) | Balanced entry and advanced demand; slight dip in Intermediate bridging |
| **Course Type Mix (Free vs. Paid)** | Free: **6,403** (**64.03%** across 38 courses)<br>Paid: **3,597** (**35.97%** across 22 courses) | Open-access (Free) courses drive nearly two-thirds of total enrollments |
| **Active User Concentration** | `1 Course`: **1,620** learners (54.0%)<br>`2–3 Courses`: **798** learners (26.6%)<br>`4+ Courses`: **582** learners (19.4%)<br>**Top 10% Learners** account for **42.34%** of enrollments | Bimodal engagement: majority single-course vs. concentrated multi-course power learners |

---

## 3. Key Governance & Operational Takeaways
1. **Youth & Young-Adult Concentration:** All 3,000 registered learners fall between ages 15 and 35, with `26–35` generating nearly half of all enrollments (47.99%) and `18–25` accounting for 37.32%. Explicitly retaining the `36–45` and `45+` bands ensures longitudinal readiness as mid-career and older-adult civic programming expands.
2. **Verified Data Integrity & Auditability:** All 10,000 transactions (spanning January 1, 2025 to December 30, 2025) passed primary-key deduplication and foreign-key validation (`UserID` and `CourseID`) with **0 orphan records** and **0 dropped rows**, documented in `data/processed/validation_report.json`.
3. **Bimodal Multi-Course Engagement:** While **54.0%** of learners (1,620 users) enrolled in exactly one course, **454 learners** (15.13%) enrolled in 9–16 courses, driving the Top 10% learner share to **42.34%** of total platform volume.
4. **Gender Parity Across Levels and Categories:** Female (50.78%) and Male (49.22%) participation remains balanced across Beginner (1,811 F / 1,762 M), Intermediate (1,509 F / 1,443 M), and Advanced (1,758 F / 1,717 M) tiers, with modest female leads in Data Science (479 vs. 437) and Cybersecurity (430 vs. 389).

---

## 4. Recommended Next Actions for PFR Stakeholders
- **Bridge Single-Course Learners to Multi-Course Pathways:** Design curated 2–3 course learning tracks—especially connecting high-volume **Beginner** and **Free** entry courses (e.g., *Social Media Strategy*, *AI Ethics*) to **Intermediate** modules—to lift the 54.0% single-course cohort.
- **Expand Outreach for Ages 36+:** Use the `36–45` and `45+` tracking bands to measure targeted recruitment for mid-career and older-adult community programs currently at 0% enrollment.
- **Align Facilitation Capacity with High-Index Categories:** Prioritize instructional support in **Data Science** (Index 109.92), **Finance** (103.68), and **Web Development** (101.28), where demand consistently leads across both `18–25` and `26–35` cohorts.
- **Monitor Quarterly Equity Slices:** Use the interactive **Age Group**, **Gender**, **Course Category**, **Course Level**, and **Course Type** filters in `app.py` to track demographic shifts across newly introduced courses.
