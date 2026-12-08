# EduPro Learner Demographics and Course Enrollment Behavior Analysis

**Context:** Unified Mentor / City of Toronto — Parks, Forestry & Recreation (PFR) Civic Learning & Workforce Development Alignment  
**Analytical Scope:** Descriptive Learner Intelligence (Demographics, Enrollment Counts, Segment Preferences, Participation Concentration)

---

## 1. Title & Abstract
- **Working Title:** *Demographic Segmentation and Course Enrollment Concentration in Civic Digital Learning: A Descriptive Analysis of the EduPro Platform*
- **Abstract Structure:**
  - **Objective:** Quantify learner demographic composition, course category popularity, instructional level preferences, and multi-course participation concentration across the EduPro catalog.
  - **Dataset:** Relational integration of `Users` (3,000 registered learners, `U00001`–`U03000`, ages 15–35), `Courses` (60 courses across 12 categories, 3 levels, and Free/Paid types), and `Transactions` (10,000 enrollment records from 2025-01-01 to 2025-12-30) sourced from `data/raw/EduPro Online Platform (1).xlsx`.
  - **Method:** Schema validation, referential integrity auditing (`UserID`, `CourseID`), standardized age-band stratification (`<18`, `18–25`, `26–35`, `36–45`, `45+`), and descriptive KPI aggregation (`data/processed/kpis_summary.csv`).
  - **Summary Findings:** All 3,000 registered users are active (100.0% activation; 3.33 average courses/learner). Enrollments are led by ages `26–35` (47.99%) and `18–25` (37.32%), show near-equal gender split (50.78% Female, 49.22% Male), favor Free courses (64.03%) and Data Science (Popularity Index 109.92), and exhibit strong concentration where the Top 10% of learners account for 42.34% of all enrollments.

---

## 2. Introduction & Public-Sector Context
- **2.1 Civic Learning Mandate:** Alignment with Toronto Parks, Forestry & Recreation (PFR) youth, young-adult, and seasonal workforce skill-building goals.
- **2.2 Problem Statement:** Understanding which demographic cohorts actively enroll, which course categories and instructional levels attract sustained participation, and where engagement concentration exists across learners.
- **2.3 Analytical Guardrails:** Strictly descriptive intelligence—focusing on equitable access, demographic representation, and curriculum alignment without predictive scoring or monetization/pricing models.

---

## 3. Data Architecture & Quality Assurance
- **3.1 Source Schema (`data/raw/EduPro Online Platform (1).xlsx`):**
  - `Users` (3,000 rows): `UserID`, `UserName`, `Age` (15–35), `Gender` (1,520 Female, 1,480 Male), `Email`.
  - `Courses` (60 rows): `CourseID`, `CourseName`, `CourseCategory` (12 categories × 5 courses), `CourseType` (38 Free, 22 Paid), `CourseLevel` (21 Beginner, 18 Intermediate, 21 Advanced), `CoursePrice`, `CourseDuration`, `CourseRating`.
  - `Transactions` (10,000 rows): `TransactionID`, `UserID`, `CourseID`, `TransactionDate` (2025-01-01 to 2025-12-30), `Amount`, `PaymentMethod`, `TeacherID`.
- **3.2 Relational Join & Integrity Checks (`src/data_pipeline.py`):**
  - Primary-key deduplication verified 0 duplicate `UserID`, `CourseID`, or `TransactionID` records and 0 invalid dates.
  - Foreign-key validation (`Transactions.UserID ∈ Users.UserID` and `Transactions.CourseID ∈ Courses.CourseID`) confirmed **0 orphan UserID rows** and **0 orphan CourseID rows** (0 dropped rows; 10,000 integrated enrollments exported to `data/processed/edupro_integrated.csv`), logged in `data/processed/validation_report.json`.
  - Age-band mapping: `<18`, `18–25`, `26–35`, `36–45`, `45+` (keeping `36–45` and `45+` explicitly defined for longitudinal schema stability as older cohorts are onboarded).

---

## 4. Exploratory Data Analysis (EDA) Empirical Findings
- **4.1 Registered vs. Active Learner Funnel:**
  - Total Registered Learners: **3,000**
  - Active Enrolled Learners (`>= 1` valid transaction): **3,000**
  - Learner Activation Rate: **100.0%** (0 unenrolled registered users)
  - Total Enrollments: **10,000** | Avg Courses per Active Learner: **3.33** (`3.3333`)
- **4.2 Age-Band Distribution & Age × Category Heatmap:**
  - `26–35`: **4,799 enrollments** (47.99% share; 1,446 learners; 3.32 avg courses/learner) — leads every category, peaking in Data Science (459) and Finance (431).
  - `18–25`: **3,732 enrollments** (37.32% share; 1,121 learners; 3.33 avg courses/learner) — peaks in Data Science (343) and Web Development (335).
  - `<18`: **1,469 enrollments** (14.69% share; 433 learners; 3.39 avg courses/learner) — peaks in Finance (136) and Web Development (132).
  - `36–45` & `45+`: **0 enrollments** (0.00% share; baseline hooks retained).
- **4.3 Gender Participation & Level Preference:**
  - **Overall Gender Split:** Female **5,078** (50.78%; 1,520 learners) vs. Male **4,922** (49.22%; 1,480 learners), a **1.03 : 1** Female-to-Male ratio.
  - **Gender × Course Category:** Near-parity across all 12 subjects; Female learners lead in Data Science (479 vs. 437), Finance (451 vs. 413), Cybersecurity (430 vs. 389), and Programming (420 vs. 386), whereas Male learners lead slightly in Marketing (421 vs. 385) and Web Development (431 vs. 413).
  - **Level Preference Distribution:** Beginner **3,573** (35.73%: 1,811 F / 1,762 M), Advanced **3,475** (34.75%: 1,758 F / 1,717 M), and Intermediate **2,952** (29.52%: 1,509 F / 1,443 M).
- **4.4 Course Popularity & Active User Concentration:**
  - **Category Popularity Index (`100 = mean 833.33 enrollments`):** Top 3 are **Data Science** (916; Index 109.92), **Finance** (864; Index 103.68), and **Web Development** (844; Index 101.28); lowest are **Marketing** and **Programming** (806 each; Index 96.72).
  - **Course Type Mix:** **Free** courses generate **6,403** enrollments (64.03%) vs. **Paid** courses at **3,597** (35.97%).
  - **Top 5 Courses:** *Data Analysis with Python* (`CR00021`, 196), *Social Media Strategy* (`CR00058`, 194), *Statistical Analysis* (`CR00025`, 192), *AI Ethics* (`CR00048`, 186), and *Machine Learning Fundamentals* (`CR00023`, 185).
  - **Participation Concentration:** **1,620** learners (54.0%) took 1 course; **798** (26.6%) took 2–3 courses (612 took 2, 186 took 3); and **582** (19.4%) took 4+ courses (including 128 taking 4 courses and 454 heavy learners taking 9–16 courses). The **Top 10% of active learners** drive **42.34%** of all enrollments.

---

## 5. Key Insights
1. **Youth & Young-Adult Core:** Registered `Users` span ages 15–35, concentrating 85.31% of enrollments in the `18–25` and `26–35` cohorts; outreach expansion is required if `36–45` and `45+` civic learners are targeted.
2. **Broad Category Parity Led by Data & Finance:** All 12 categories attract between 806 and 916 enrollments (Popularity Index 96.72–109.92), with **Data Science** leading overall and **Beginner** (35.73%) slightly edging **Advanced** (34.75%) while **Intermediate** (29.52%) trails.
3. **Strong Gender Equity Across Tiers:** Female and Male learners participate at nearly identical rates across every age group, course type (Free: 3,261 F / 3,142 M; Paid: 1,817 F / 1,780 M), and skill level.
4. **Bimodal Engagement & Power-Learner Concentration:** Over half of learners (54.0%) enroll in only 1 course, yet a distinct heavy-user cluster (9–16 courses) pulls the platform average up to 3.33 courses/learner and gives the Top 10% of learners a 42.34% share of total enrollments.

---

## 6. Evidence-Based Recommendations
- **Curriculum & Level Pathways:** Strengthen **Intermediate** bridging modules (currently lowest at 29.52%) to guide the 54.0% single-course cohort from **Beginner** entry courses into **Advanced** tracks.
- **Targeted Civic Outreach (Ages 36+):** Leverage existing `36–45` and `45+` reporting hooks to measure mid-career and older-adult onboarding campaigns.
- **Scale Free Open-Access Entry Points:** Given that **Free** courses account for 64.03% of enrollments and 4 of the top 5 individual courses, maintain free starter offerings in high-demand areas like Data Science, AI, and Digital Marketing.
- **Sustain Power-Learner Retention:** Engage the 454 heavy learners (9–16 courses) with structured multi-course certificates or peer-mentorship roles without gating access for single-course newcomers.

---

## 7. Limitations & Future Descriptive Extensions
- Current `Users` snapshot covers ages 15–35 (`36–45` and `45+` remain empty until new cohorts register).
- Analysis reflects enrollment transactions across 2025 rather than post-enrollment completion rates or learning outcomes.
- Future descriptive additions may incorporate `Teachers` instructional context (`YearsOfExperience`, `Expertise`) or regional geographic aggregation while maintaining strict privacy and descriptive-only guardrails.
