"""
SQLite database helpers for the Sterimed Quality Monitoring Dashboard.

Features:
- Creates SQLite database from inspection CSV.
- Stores medical-device inspection records.
- Supports batch-wise quality tracking.
- Supports product-wise quality analysis.
- Provides SQL query loading.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

CSV_PATH = ROOT / "data" / "quality_inspections.csv"

DB_PATH = ROOT / "data" / "quality.db"

SQL_PATH = ROOT / "sql" / "queries.sql"


# --------------------------------------------------
# REQUIRED DATABASE COLUMNS
# --------------------------------------------------

REQUIRED_COLUMNS = [
    "inspection_id",
    "batch_id",
    "date",
    "production_line",
    "product_model",
    "status",
    "defect_type",
    "severity",
]


# --------------------------------------------------
# BUILD DATABASE
# --------------------------------------------------

def build_db(db_path: Path = DB_PATH) -> Path:
    """
    Build or rebuild SQLite database from inspection CSV.

    Every inspection record is stored in the
    inspections table.
    """

    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"Inspection dataset not found: {CSV_PATH}"
        )

    # Read inspection dataset
    df = pd.read_csv(
        CSV_PATH,
        parse_dates=["date"]
    )

    # Validate dataset structure
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Create database directory if necessary
    db_path = Path(db_path)
    db_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Connect to SQLite
    con = sqlite3.connect(db_path)

    try:

        # Store inspection records
        df.to_sql(
            "inspections",
            con,
            if_exists="replace",
            index=False
        )

        # Create indexes for faster queries
        indexes = [
            """
            CREATE INDEX IF NOT EXISTS idx_date
            ON inspections(date)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_line
            ON inspections(production_line)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_batch
            ON inspections(batch_id)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_product
            ON inspections(product_model)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_status
            ON inspections(status)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_defect
            ON inspections(defect_type)
            """,

            """
            CREATE INDEX IF NOT EXISTS idx_severity
            ON inspections(severity)
            """
        ]

        for query in indexes:
            con.execute(query)

        con.commit()

    finally:
        con.close()

    print("\nDatabase created successfully!")
    print(f"Database location: {db_path}")
    print(f"Total inspection records: {len(df):,}")
    print(
        f"Unique batches: {df['batch_id'].nunique():,}"
    )
    print(
        f"Medical products: {df['product_model'].nunique()}"
    )

    return db_path


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection(
    db_path: Path = DB_PATH
) -> sqlite3.Connection:
    """
    Return SQLite database connection.

    Automatically builds the database if it
    does not already exist.
    """

    db_path = Path(db_path)

    if not db_path.exists():
        build_db(db_path)

    return sqlite3.connect(
        db_path,
        check_same_thread=False
    )


# --------------------------------------------------
# BATCH-WISE QUALITY SUMMARY
# --------------------------------------------------

def get_batch_summary(
    db_path: Path = DB_PATH
) -> pd.DataFrame:
    """
    Generate quality summary for every batch.

    Calculates:
    - Total inspected
    - Accepted products
    - Rejected products
    - Rejection percentage
    """

    query = """
    SELECT

        batch_id,

        product_model,

        production_line,

        MIN(date) AS manufacturing_date,

        COUNT(*) AS total_inspected,

        SUM(
            CASE
                WHEN status = 'Pass' THEN 1
                ELSE 0
            END
        ) AS accepted_quantity,

        SUM(
            CASE
                WHEN status = 'Fail' THEN 1
                ELSE 0
            END
        ) AS rejected_quantity,

        ROUND(
            100.0 * SUM(
                CASE
                    WHEN status = 'Fail' THEN 1
                    ELSE 0
                END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    GROUP BY
        batch_id,
        product_model,
        production_line

    ORDER BY manufacturing_date DESC
    """

    with get_connection(db_path) as con:
        return pd.read_sql_query(
            query,
            con
        )


# --------------------------------------------------
# INDIVIDUAL BATCH DETAILS
# --------------------------------------------------

def get_batch_details(
    batch_id: str,
    db_path: Path = DB_PATH
) -> pd.DataFrame:
    """
    Retrieve all inspection records
    belonging to a particular batch.
    """

    query = """
    SELECT *

    FROM inspections

    WHERE batch_id = ?

    ORDER BY date
    """

    with get_connection(db_path) as con:
        return pd.read_sql_query(
            query,
            con,
            params=(batch_id,)
        )


# --------------------------------------------------
# DEFECT ANALYSIS
# --------------------------------------------------

def get_defect_summary(
    db_path: Path = DB_PATH
) -> pd.DataFrame:
    """
    Calculate defect distribution
    across medical-device products.
    """

    query = """
    SELECT

        product_model,

        defect_type,

        severity,

        COUNT(*) AS defect_count

    FROM inspections

    WHERE status = 'Fail'

    GROUP BY
        product_model,
        defect_type,
        severity

    ORDER BY defect_count DESC
    """

    with get_connection(db_path) as con:
        return pd.read_sql_query(
            query,
            con
        )


# --------------------------------------------------
# PRODUCT-WISE QUALITY ANALYSIS
# --------------------------------------------------

def get_product_summary(
    db_path: Path = DB_PATH
) -> pd.DataFrame:
    """
    Calculate inspection and rejection
    statistics for each medical product.
    """

    query = """
    SELECT

        product_model,

        COUNT(*) AS total_inspected,

        SUM(
            CASE
                WHEN status = 'Pass' THEN 1
                ELSE 0
            END
        ) AS accepted,

        SUM(
            CASE
                WHEN status = 'Fail' THEN 1
                ELSE 0
            END
        ) AS rejected,

        ROUND(
            100.0 * SUM(
                CASE
                    WHEN status = 'Fail' THEN 1
                    ELSE 0
                END
            ) / COUNT(*),
            2
        ) AS rejection_rate

    FROM inspections

    GROUP BY product_model

    ORDER BY rejection_rate DESC
    """

    with get_connection(db_path) as con:
        return pd.read_sql_query(
            query,
            con
        )


# --------------------------------------------------
# LOAD NAMED SQL QUERIES
# --------------------------------------------------

def load_named_queries(
    path: Path = SQL_PATH
) -> dict[str, str]:
    """
    Parse sql/queries.sql into a dictionary.

    Uses markers:

    -- name: query_name
    """

    queries: dict[str, str] = {}

    name: str | None = None

    buf: list[str] = []

    if not path.exists():
        return queries

    for line in path.read_text(
        encoding="utf-8"
    ).splitlines():

        stripped = line.strip()

        if stripped.lower().startswith("-- name:"):

            if name:
                queries[name] = "\n".join(buf).strip()

            name = stripped.split(
                ":",
                1
            )[1].strip()

            buf = []

        elif name and not stripped.startswith("--"):

            buf.append(line)

    if name:
        queries[name] = "\n".join(buf).strip()

    return queries


# --------------------------------------------------
# MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    print("\n===================================")
    print(" STERIMED QUALITY DATABASE")
    print("===================================")

    # Rebuild database from latest CSV
    path = build_db()

    # Connect to database
    con = get_connection()

    try:

        # Total inspection records
        total = con.execute(
            "SELECT COUNT(*) FROM inspections"
        ).fetchone()[0]

        # Total batches
        batches = con.execute(
            "SELECT COUNT(DISTINCT batch_id) FROM inspections"
        ).fetchone()[0]

        # Total medical products
        products = con.execute(
            "SELECT COUNT(DISTINCT product_model) FROM inspections"
        ).fetchone()[0]

        print(f"\nDatabase: {path}")

        print(f"Total inspections: {total:,}")

        print(f"Total batches: {batches:,}")

        print(f"Total products: {products}")

    finally:
        con.close()

    # Display batch summary
    print("\nSample batch summary:")

    print(
        get_batch_summary().head(5).to_string(index=False)
    )

    # Display SQL queries
    print("\nAvailable SQL queries:")

    print(
        list(load_named_queries().keys())
    )

    print("\nDatabase setup completed successfully!")