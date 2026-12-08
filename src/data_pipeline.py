"""EduPro Learner Demographics & Course Enrollment Data Pipeline.

Loads raw Users, Courses, and Transactions tables from
``data/raw/EduPro Online Platform (1).xlsx`` (or separate tabular files),
validates schemas and referential integrity, builds standardized age bands,
computes descriptive learner KPIs, and exports cleaned datasets to
``data/processed/``.

Guardrails:
- Descriptive learner intelligence only (no predictive modeling or pricing).
- Synthetic placeholder generation (``--generate-sample``) is strictly
  isolated to ``synthetic_sample/`` directories and labeled
  ``SYNTHETIC_PLACEHOLDER`` so real policy datasets are never mixed with
  synthetic rows.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("edupro_pipeline")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SYNTHETIC_RAW_DIR = RAW_DIR / "synthetic_sample"
SYNTHETIC_PROCESSED_DIR = PROCESSED_DIR / "synthetic_sample"
DEFAULT_WORKBOOK_NAME = "EduPro Online Platform (1).xlsx"

AGE_BAND_ORDER = ["<18", "18–25", "26–35", "36–45", "45+"]
AGE_BINS = [-np.inf, 18, 26, 36, 46, np.inf]

USERS_REQUIRED_COLS = ["UserID", "UserName", "Age", "Gender", "Email"]
COURSES_REQUIRED_COLS = [
    "CourseID",
    "CourseName",
    "CourseCategory",
    "CourseType",
    "CourseLevel",
]
TRANSACTIONS_REQUIRED_COLS = [
    "TransactionID",
    "UserID",
    "CourseID",
    "TransactionDate",
]


def find_raw_workbook(directory: Path) -> Optional[Path]:
    """Locate the multi-sheet EduPro Excel workbook in raw_dir."""
    preferred = directory / DEFAULT_WORKBOOK_NAME
    if preferred.exists():
        return preferred
    for candidate in sorted(directory.glob("*.xlsx")):
        if candidate.is_file():
            return candidate
    return None


def read_workbook_tables(workbook_path: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read Users, Courses, and Transactions sheets from an Excel workbook."""
    xl = pd.ExcelFile(workbook_path, engine="openpyxl")
    sheet_map = {name.strip().lower(): name for name in xl.sheet_names}
    required_sheets = ("users", "courses", "transactions")
    missing_sheets = [s for s in required_sheets if s not in sheet_map]
    if missing_sheets:
        raise ValueError(
            f"Workbook {workbook_path.name} is missing sheet(s): {missing_sheets}. "
            f"Found sheets: {xl.sheet_names}"
        )

    users_df = xl.parse(sheet_map["users"], dtype=str)
    courses_df = xl.parse(sheet_map["courses"], dtype=str)
    tx_df = xl.parse(sheet_map["transactions"], dtype=str)
    for df in (users_df, courses_df, tx_df):
        df.columns = [str(col).strip() for col in df.columns]
    return users_df, courses_df, tx_df


def find_raw_file(directory: Path, stem: str) -> Optional[Path]:
    """Locate a raw table file by stem across supported tabular extensions."""
    for ext in (".csv", ".tsv", ".txt", ".xlsx", ".xls"):
        candidate = directory / f"{stem}{ext}"
        if candidate.exists():
            return candidate
    return None


def read_tabular_file(path: Path) -> pd.DataFrame:
    """Read CSV, TSV, or Excel file with automatic delimiter detection."""
    suffix = path.suffix.lower()
    if suffix in (".xlsx", ".xls"):
        df = pd.read_excel(path, dtype=str)
    elif suffix == ".tsv":
        df = pd.read_csv(path, sep="\t", dtype=str, encoding="utf-8-sig")
    else:
        with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
            first_line = handle.readline()
        sep = "\t" if "\t" in first_line and "," not in first_line else ","
        df = pd.read_csv(path, sep=sep, dtype=str, encoding="utf-8-sig")

    df.columns = [str(col).strip() for col in df.columns]
    return df


def validate_columns(df: pd.DataFrame, required: list[str], table_name: str) -> None:
    """Ensure all required columns are present in a loaded table."""
    missing = [col for col in required if col not in df.columns]
    if missing:
        raise ValueError(
            f"{table_name} table is missing required columns: {missing}. "
            f"Found: {list(df.columns)}"
        )


def assign_age_band(ages: pd.Series) -> pd.Categorical:
    """Map numeric ages into ordered demographic age bands."""
    numeric_ages = pd.to_numeric(ages, errors="coerce")
    bands = pd.cut(
        numeric_ages,
        bins=AGE_BINS,
        labels=AGE_BAND_ORDER,
        right=False,
    )
    return pd.Categorical(bands, categories=AGE_BAND_ORDER, ordered=True)


def _strip_string_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim leading/trailing whitespace on all string/object columns."""
    cleaned = df.copy()
    for col in cleaned.columns:
        if pd.api.types.is_object_dtype(cleaned[col]) or pd.api.types.is_string_dtype(
            cleaned[col]
        ):
            cleaned[col] = cleaned[col].astype("string").str.strip()
    return cleaned


def clean_users(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean Users table, standardize Gender and Age bands, and remove duplicate IDs."""
    validate_columns(df, USERS_REQUIRED_COLS, "Users")
    users = _strip_string_columns(df)

    initial_rows = len(users)
    users = users.dropna(subset=["UserID"]).copy()
    users = users[users["UserID"].str.len() > 0].copy()

    dup_count = int(users.duplicated(subset=["UserID"], keep="first").sum())
    users = users.drop_duplicates(subset=["UserID"], keep="first").copy()

    users["Age"] = pd.to_numeric(users["Age"], errors="coerce")
    invalid_age_count = int(users["Age"].isna().sum() + (users["Age"] < 0).sum())
    users.loc[users["Age"] < 0, "Age"] = np.nan

    users["AgeGroup"] = assign_age_band(users["Age"]).astype(str)
    users.loc[users["Age"].isna(), "AgeGroup"] = "Unknown"

    users["Gender"] = (
        users["Gender"]
        .fillna("Unknown")
        .replace({"": "Unknown", "nan": "Unknown", "None": "Unknown"})
        .str.title()
    )

    stats = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(users),
        "duplicate_user_ids_removed": dup_count,
        "invalid_ages": invalid_age_count,
    }
    return users, stats


def clean_courses(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean Courses table and enforce unique CourseID."""
    validate_columns(df, COURSES_REQUIRED_COLS, "Courses")
    courses = _strip_string_columns(df)

    initial_rows = len(courses)
    courses = courses.dropna(subset=["CourseID"]).copy()
    courses = courses[courses["CourseID"].str.len() > 0].copy()

    dup_count = int(courses.duplicated(subset=["CourseID"], keep="first").sum())
    courses = courses.drop_duplicates(subset=["CourseID"], keep="first").copy()

    for col in ("CourseName", "CourseCategory", "CourseType", "CourseLevel"):
        courses[col] = courses[col].fillna("Unspecified").replace({"": "Unspecified"})

    stats = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(courses),
        "duplicate_course_ids_removed": dup_count,
    }
    return courses, stats


def clean_transactions(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clean Transactions table, parse dates, and deduplicate TransactionID."""
    validate_columns(df, TRANSACTIONS_REQUIRED_COLS, "Transactions")
    tx = _strip_string_columns(df)

    initial_rows = len(tx)
    tx = tx.dropna(subset=["TransactionID", "UserID", "CourseID"]).copy()
    tx = tx[
        (tx["TransactionID"].str.len() > 0)
        & (tx["UserID"].str.len() > 0)
        & (tx["CourseID"].str.len() > 0)
    ].copy()

    dup_count = int(tx.duplicated(subset=["TransactionID"], keep="first").sum())
    tx = tx.drop_duplicates(subset=["TransactionID"], keep="first").copy()

    tx["TransactionDate"] = pd.to_datetime(tx["TransactionDate"], errors="coerce")
    invalid_dates = int(tx["TransactionDate"].isna().sum())

    stats = {
        "initial_rows": initial_rows,
        "cleaned_rows": len(tx),
        "duplicate_transaction_ids_removed": dup_count,
        "invalid_transaction_dates": invalid_dates,
    }
    return tx, stats


def validate_referential_integrity(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    tx: pd.DataFrame,
) -> dict:
    """Validate UserID and CourseID foreign keys across Transactions."""
    valid_users = set(users["UserID"].dropna())
    valid_courses = set(courses["CourseID"].dropna())

    tx_user_match = tx["UserID"].isin(valid_users)
    tx_course_match = tx["CourseID"].isin(valid_courses)
    fully_valid = tx_user_match & tx_course_match

    orphan_user_ids = sorted(set(tx.loc[~tx_user_match, "UserID"].dropna()))
    orphan_course_ids = sorted(set(tx.loc[~tx_course_match, "CourseID"].dropna()))

    active_users = set(tx.loc[fully_valid, "UserID"])
    unenrolled_users = valid_users - active_users

    return {
        "total_transactions": int(len(tx)),
        "valid_joined_enrollments": int(fully_valid.sum()),
        "orphan_user_transactions": int((~tx_user_match).sum()),
        "orphan_course_transactions": int((~tx_course_match).sum()),
        "unique_orphan_user_ids_count": len(orphan_user_ids),
        "unique_orphan_course_ids_count": len(orphan_course_ids),
        "total_registered_users": len(valid_users),
        "active_enrolled_users": len(active_users),
        "unenrolled_users": len(unenrolled_users),
    }


def build_integrated_dataset(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    tx: pd.DataFrame,
    data_source: str = "REAL",
) -> pd.DataFrame:
    """Join Transactions <-> Users <-> Courses on validated keys."""
    valid_tx = tx[
        tx["UserID"].isin(users["UserID"]) & tx["CourseID"].isin(courses["CourseID"])
    ].copy()

    integrated = valid_tx.merge(users, on="UserID", how="inner").merge(
        courses, on="CourseID", how="inner"
    )

    integrated["TransactionYear"] = integrated["TransactionDate"].dt.year.astype(
        "Int64"
    )
    integrated["TransactionMonth"] = integrated["TransactionDate"].dt.to_period(
        "M"
    ).astype(str)
    integrated["DataSource"] = data_source
    return integrated


def _make_kpi_row(
    group: str,
    segment: str,
    name: str,
    value: float | int,
    unit: str,
    data_source: str,
) -> dict:
    return {
        "MetricGroup": group,
        "Segment": segment,
        "MetricName": name,
        "MetricValue": round(float(value), 4) if isinstance(value, float) else value,
        "Unit": unit,
        "DataSource": data_source,
    }


def compute_kpis(
    integrated: pd.DataFrame,
    users: pd.DataFrame,
    courses: pd.DataFrame,
    integrity: dict,
    data_source: str = "REAL",
) -> pd.DataFrame:
    """Compute core descriptive learner intelligence KPIs and behavioral metrics."""
    rows: list[dict] = []

    total_users = len(users)
    active_users = integrated["UserID"].nunique()
    total_enrollments = len(integrated)
    unique_courses_enrolled = integrated["CourseID"].nunique()

    activation_rate = (active_users / total_users * 100.0) if total_users else 0.0
    avg_courses_active = (total_enrollments / active_users) if active_users else 0.0
    avg_courses_registered = (
        (total_enrollments / total_users) if total_users else 0.0
    )

    rows.extend(
        [
            _make_kpi_row(
                "Overview", "All", "Total Registered Learners", total_users, "learners", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Active Enrolled Learners", active_users, "learners", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Learner Activation Rate", activation_rate, "%", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Total Enrollments", total_enrollments, "enrollments", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Total Catalog Courses", len(courses), "courses", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Unique Courses Enrolled", unique_courses_enrolled, "courses", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Avg Courses per Active Learner", avg_courses_active, "courses/learner", data_source
            ),
            _make_kpi_row(
                "Overview", "All", "Avg Courses per Registered Learner", avg_courses_registered, "courses/learner", data_source
            ),
        ]
    )

    # Enrollments & Registered Learners across all defined age bands
    age_enroll = (
        integrated["AgeGroup"]
        .value_counts()
        .reindex(AGE_BAND_ORDER, fill_value=0)
    )
    age_users = (
        users["AgeGroup"]
        .value_counts()
        .reindex(AGE_BAND_ORDER, fill_value=0)
    )
    for band in AGE_BAND_ORDER:
        cnt = int(age_enroll[band])
        pct = (cnt / total_enrollments * 100.0) if total_enrollments else 0.0
        rows.append(
            _make_kpi_row("Age Group", band, "Enrollments", cnt, "enrollments", data_source)
        )
        rows.append(
            _make_kpi_row("Age Group", band, "Enrollment Share", pct, "%", data_source)
        )
        rows.append(
            _make_kpi_row(
                "Age Group", band, "Registered Learners", int(age_users[band]), "learners", data_source
            )
        )

    # Gender Participation Ratio
    gender_enroll = integrated["Gender"].value_counts()
    for gender, cnt in gender_enroll.items():
        pct = (cnt / total_enrollments * 100.0) if total_enrollments else 0.0
        rows.append(
            _make_kpi_row(
                "Gender", str(gender), "Enrollments", int(cnt), "enrollments", data_source
            )
        )
        rows.append(
            _make_kpi_row(
                "Gender", str(gender), "Gender Participation Share", pct, "%", data_source
            )
        )

    # Category Popularity Index (100 = mean enrollments per category)
    cat_counts = integrated["CourseCategory"].value_counts()
    mean_cat = cat_counts.mean() if len(cat_counts) else 0.0
    for cat, cnt in cat_counts.items():
        share = (cnt / total_enrollments * 100.0) if total_enrollments else 0.0
        pop_index = (cnt / mean_cat * 100.0) if mean_cat else 0.0
        rows.append(
            _make_kpi_row(
                "Course Category", str(cat), "Enrollments", int(cnt), "enrollments", data_source
            )
        )
        rows.append(
            _make_kpi_row(
                "Course Category", str(cat), "Enrollment Share", share, "%", data_source
            )
        )
        rows.append(
            _make_kpi_row(
                "Course Category", str(cat), "Category Popularity Index", pop_index, "index (100=avg)", data_source
            )
        )

    # Level Preference Distribution
    level_counts = integrated["CourseLevel"].value_counts()
    for level, cnt in level_counts.items():
        share = (cnt / total_enrollments * 100.0) if total_enrollments else 0.0
        rows.append(
            _make_kpi_row(
                "Course Level", str(level), "Enrollments", int(cnt), "enrollments", data_source
            )
        )
        rows.append(
            _make_kpi_row(
                "Course Level", str(level), "Level Preference Share", share, "%", data_source
            )
        )

    # Course Type Distribution
    type_counts = integrated["CourseType"].value_counts()
    for ctype, cnt in type_counts.items():
        share = (cnt / total_enrollments * 100.0) if total_enrollments else 0.0
        rows.append(
            _make_kpi_row(
                "Course Type", str(ctype), "Enrollments", int(cnt), "enrollments", data_source
            )
        )
        rows.append(
            _make_kpi_row(
                "Course Type", str(ctype), "Course Type Share", share, "%", data_source
            )
        )

    # Active User Concentration
    if active_users > 0:
        user_course_counts = integrated.groupby("UserID")["CourseID"].count()
        buckets = {
            "1 Course": int((user_course_counts == 1).sum()),
            "2–3 Courses": int(((user_course_counts >= 2) & (user_course_counts <= 3)).sum()),
            "4+ Courses": int((user_course_counts >= 4).sum()),
        }
        for bucket_name, cnt in buckets.items():
            rows.append(
                _make_kpi_row(
                    "User Concentration", bucket_name, "Active Learners", cnt, "learners", data_source
                )
            )
        top_n = max(1, int(np.ceil(active_users * 0.10)))
        top_10_share = (
            user_course_counts.sort_values(ascending=False).head(top_n).sum()
            / total_enrollments
            * 100.0
        )
        rows.append(
            _make_kpi_row(
                "User Concentration", "Top 10% Active Learners", "Enrollment Share", top_10_share, "%", data_source
            )
        )

    # Referential Integrity Summary
    rows.append(
        _make_kpi_row(
            "Data Integrity", "Transactions", "Orphan UserID Count", integrity["orphan_user_transactions"], "rows", data_source
        )
    )
    rows.append(
        _make_kpi_row(
            "Data Integrity", "Transactions", "Orphan CourseID Count", integrity["orphan_course_transactions"], "rows", data_source
        )
    )

    return pd.DataFrame(rows)


def compute_users_only_kpis(users: pd.DataFrame) -> pd.DataFrame:
    """Compute demographic-only KPIs when Courses or Transactions are not yet available."""
    rows: list[dict] = [
        _make_kpi_row("Overview", "All", "Total Registered Learners", len(users), "learners", "REAL_USERS_ONLY"),
        _make_kpi_row("Overview", "All", "Average Learner Age", float(users["Age"].mean()), "years", "REAL_USERS_ONLY"),
    ]
    age_users = users["AgeGroup"].value_counts().reindex(AGE_BAND_ORDER, fill_value=0)
    for band in AGE_BAND_ORDER:
        cnt = int(age_users[band])
        pct = (cnt / len(users) * 100.0) if len(users) else 0.0
        rows.append(_make_kpi_row("Age Group", band, "Registered Learners", cnt, "learners", "REAL_USERS_ONLY"))
        rows.append(_make_kpi_row("Age Group", band, "Learner Share", pct, "%", "REAL_USERS_ONLY"))

    for gender, cnt in users["Gender"].value_counts().items():
        pct = (cnt / len(users) * 100.0) if len(users) else 0.0
        rows.append(_make_kpi_row("Gender", str(gender), "Registered Learners", int(cnt), "learners", "REAL_USERS_ONLY"))
        rows.append(_make_kpi_row("Gender", str(gender), "Gender Share", pct, "%", "REAL_USERS_ONLY"))

    return pd.DataFrame(rows)


def generate_synthetic_sample(
    real_raw_dir: Path,
    synthetic_raw_dir: Path,
    seed: int = 42,
) -> tuple[Path, Path, Path]:
    """Generate isolated synthetic placeholder CSVs for previewing the full pipeline.

    Never overwrites real files in ``data/raw/``. Writes strictly to
    ``data/raw/synthetic_sample/``.
    """
    rng = np.random.default_rng(seed)
    synthetic_raw_dir.mkdir(parents=True, exist_ok=True)

    real_users_path = find_raw_file(real_raw_dir, "users")
    users_out = synthetic_raw_dir / "users.csv"
    courses_out = synthetic_raw_dir / "courses.csv"
    tx_out = synthetic_raw_dir / "transactions.csv"

    if real_users_path is not None:
        users_df, _ = clean_users(read_tabular_file(real_users_path))
        logger.info(
            "Using existing UserIDs from %s to build aligned synthetic sample tables in %s.",
            real_users_path,
            synthetic_raw_dir,
        )
        users_df[["UserID", "UserName", "Age", "Gender", "Email"]].to_csv(
            users_out, index=False
        )
    else:
        n_users = 3000
        user_ids = [f"U{i:05d}" for i in range(1, n_users + 1)]
        ages = rng.integers(15, 36, size=n_users)
        genders = rng.choice(["Female", "Male", "Non-Binary"], size=n_users, p=[0.49, 0.48, 0.03])
        users_df = pd.DataFrame(
            {
                "UserID": user_ids,
                "UserName": [f"Learner_{i:05d}" for i in range(1, n_users + 1)],
                "Age": ages,
                "Gender": genders,
                "Email": [f"learner{i:05d}@example.org" for i in range(1, n_users + 1)],
            }
        )
        users_df.to_csv(users_out, index=False)

    categories = [
        "Digital Skills",
        "Outdoor & Recreation",
        "Leadership & Civic",
        "Health & Wellness",
        "Environmental Stewardship",
        "Arts & Culture",
    ]
    course_types = ["Self-Paced", "Instructor-Led", "Hybrid Workshop"]
    course_levels = ["Beginner", "Intermediate", "Advanced"]

    course_rows = []
    for idx in range(1, 49):
        cat = categories[(idx - 1) % len(categories)]
        ctype = course_types[(idx - 1) % len(course_types)]
        level = course_levels[(idx - 1) % len(course_levels)]
        course_rows.append(
            {
                "CourseID": f"C{idx:04d}",
                "CourseName": f"[SAMPLE] {cat} Module {idx}",
                "CourseCategory": cat,
                "CourseType": ctype,
                "CourseLevel": level,
            }
        )
    courses_df = pd.DataFrame(course_rows)
    courses_df.to_csv(courses_out, index=False)

    # Simulate realistic descriptive enrollment concentration (~2,200 active out of 3,000)
    all_uids = users_df["UserID"].tolist()
    all_cids = courses_df["CourseID"].tolist()
    active_uids = rng.choice(all_uids, size=min(2250, len(all_uids)), replace=False)

    tx_records = []
    tx_counter = 1
    base_date = pd.Timestamp("2025-01-01")
    for uid in active_uids:
        n_courses = int(rng.choice([1, 2, 3, 4, 5], p=[0.42, 0.28, 0.17, 0.08, 0.05]))
        chosen_courses = rng.choice(all_cids, size=min(n_courses, len(all_cids)), replace=False)
        for cid in chosen_courses:
            day_offset = int(rng.integers(0, 365))
            tx_records.append(
                {
                    "TransactionID": f"T{tx_counter:06d}",
                    "UserID": uid,
                    "CourseID": cid,
                    "TransactionDate": (base_date + pd.Timedelta(days=day_offset)).strftime(
                        "%Y-%m-%d"
                    ),
                }
            )
            tx_counter += 1

    pd.DataFrame(tx_records).to_csv(tx_out, index=False)
    logger.warning(
        "Generated SYNTHETIC PLACEHOLDER files in %s. Never use synthetic outputs for real reporting.",
        synthetic_raw_dir,
    )
    return users_out, courses_out, tx_out


def run_pipeline(
    raw_dir: Path,
    processed_dir: Path,
    is_synthetic: bool = False,
) -> int:
    """Execute full ingestion, cleaning, integrity validation, and KPI export."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    data_source = "SYNTHETIC_PLACEHOLDER" if is_synthetic else "REAL"

    workbook_path = None if is_synthetic else find_raw_workbook(raw_dir)
    if workbook_path is not None:
        logger.info("Loading Users, Courses, and Transactions from Excel workbook: %s", workbook_path)
        raw_users, raw_courses, raw_tx = read_workbook_tables(workbook_path)
        users_df, user_stats = clean_users(raw_users)
        courses_df, course_stats = clean_courses(raw_courses)
        tx_df, tx_stats = clean_transactions(raw_tx)
    else:
        users_path = find_raw_file(raw_dir, "users")
        courses_path = find_raw_file(raw_dir, "courses")
        tx_path = find_raw_file(raw_dir, "transactions")

        missing_files = []
        if users_path is None:
            missing_files.append("users.csv / users.tsv")
        if courses_path is None:
            missing_files.append("courses.csv")
        if tx_path is None:
            missing_files.append("transactions.csv")

        if users_path is not None and (courses_path is None or tx_path is None):
            logger.warning(
                "Partial dataset detected in %s. Missing: %s.",
                raw_dir,
                ", ".join(missing_files),
            )
            users_df, user_stats = clean_users(read_tabular_file(users_path))
            users_df.to_csv(processed_dir / "users_cleaned.csv", index=False)
            users_kpis = compute_users_only_kpis(users_df)
            users_kpis.to_csv(processed_dir / "kpis_summary.csv", index=False)
            summary = {
                "status": "PARTIAL_USERS_ONLY",
                "missing_files": missing_files,
                "users_stats": user_stats,
            }
            (processed_dir / "validation_report.json").write_text(
                json.dumps(summary, indent=2), encoding="utf-8"
            )
            logger.info(
                "Exported cleaned Users (%d rows) and demographic KPIs to %s. "
                "Add courses.csv and transactions.csv for full relational joins, "
                "or run with --generate-sample for an isolated synthetic preview.",
                len(users_df),
                processed_dir,
            )
            return 0

        if missing_files:
            logger.warning(
                "Missing required raw files in %s: %s. "
                "Place %s or raw CSVs in data/raw/ or pass --generate-sample for an isolated synthetic preview.",
                raw_dir,
                ", ".join(missing_files),
                DEFAULT_WORKBOOK_NAME,
            )
            return 1

        assert users_path and courses_path and tx_path
        users_df, user_stats = clean_users(read_tabular_file(users_path))
        courses_df, course_stats = clean_courses(read_tabular_file(courses_path))
        tx_df, tx_stats = clean_transactions(read_tabular_file(tx_path))

    integrity = validate_referential_integrity(users_df, courses_df, tx_df)
    dropped_rows = integrity["total_transactions"] - integrity["valid_joined_enrollments"]
    if dropped_rows > 0:
        logger.warning(
            "Referential integrity issues detected: %d orphan UserID rows, %d orphan CourseID rows (%d unmatched transaction rows dropped).",
            integrity["orphan_user_transactions"],
            integrity["orphan_course_transactions"],
            dropped_rows,
        )
    else:
        logger.info(
            "Referential integrity verified: all %d transactions match valid UserID and CourseID keys (0 rows dropped).",
            integrity["total_transactions"],
        )

    integrated = build_integrated_dataset(
        users_df, courses_df, tx_df, data_source=data_source
    )
    kpis = compute_kpis(
        integrated, users_df, courses_df, integrity, data_source=data_source
    )

    users_df.to_csv(processed_dir / "users_cleaned.csv", index=False)
    integrated.to_csv(processed_dir / "edupro_integrated.csv", index=False)
    kpis.to_csv(processed_dir / "kpis_summary.csv", index=False)

    validation_report = {
        "status": "COMPLETE",
        "data_source": data_source,
        "users_stats": user_stats,
        "courses_stats": course_stats,
        "transactions_stats": tx_stats,
        "referential_integrity": integrity,
    }
    (processed_dir / "validation_report.json").write_text(
        json.dumps(validation_report, indent=2), encoding="utf-8"
    )

    logger.info(
        "[%s] Pipeline complete: %d integrated enrollments across %d active learners (%d registered). Saved to %s",
        data_source,
        len(integrated),
        integrity["active_enrolled_users"],
        integrity["total_registered_users"],
        processed_dir,
    )
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="EduPro Learner Demographics & Course Enrollment Data Pipeline"
    )
    parser.add_argument(
        "--generate-sample",
        action="store_true",
        help=(
            "Generate isolated synthetic placeholder Courses and Transactions "
            "(and Users if missing) in data/raw/synthetic_sample/ and export "
            "preview outputs to data/processed/synthetic_sample/."
        ),
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed used when --generate-sample is specified.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.generate_sample:
        generate_synthetic_sample(RAW_DIR, SYNTHETIC_RAW_DIR, seed=args.seed)
        return run_pipeline(
            SYNTHETIC_RAW_DIR, SYNTHETIC_PROCESSED_DIR, is_synthetic=True
        )
    return run_pipeline(RAW_DIR, PROCESSED_DIR, is_synthetic=False)


if __name__ == "__main__":
    raise SystemExit(main())

