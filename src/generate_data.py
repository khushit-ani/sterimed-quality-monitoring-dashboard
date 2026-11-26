"""Generate simulated medical-device quality inspection data
for the Sterimed Quality Monitoring Dashboard.

Data represents hypothetical manufacturing inspections
for medical disposable products.

Run: python src/generate_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


# Random generator for reproducible data
RNG = np.random.default_rng(42)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
OUT = DATA_DIR / "quality_inspections.csv"


# Dataset configuration
N = 60000
BATCH_SIZE = 100
NUM_BATCHES = N // BATCH_SIZE

BASE_RATE = 0.045

START = np.datetime64("2025-01-01")


# Production lines
LINES = [
    "Line A",
    "Line B",
    "Line C",
    "Line D"
]


# Medical products
PRODUCTS = [
    "Foley Catheter",
    "Endotracheal Tube",
    "Suction Catheter",
    "Tracheostomy Tube",
    "Chest Drainage Catheter"
]


# Medical device defect categories
DEFECT_TYPES = [
    "Dimensional Defect",
    "Surface Defect",
    "Leakage",
    "Packaging Defect",
    "Visual Defect",
    "Connector Defect",
    "Material Defect"
]


# Probability distribution of defect types
DEFECT_WEIGHTS = np.array([
    0.28,
    0.20,
    0.16,
    0.12,
    0.10,
    0.08,
    0.06
])


# Defect severity
SEVERITIES = [
    "Minor",
    "Major",
    "Critical"
]

SEV_WEIGHTS = [0.6, 0.3, 0.1]


# Defect probability by production line
LINE_FACTOR = {
    "Line A": 0.8,
    "Line B": 1.0,
    "Line C": 1.1,
    "Line D": 1.6
}


# Defect probability by product
PRODUCT_FACTOR = {
    "Foley Catheter": 1.0,
    "Endotracheal Tube": 1.1,
    "Suction Catheter": 0.95,
    "Tracheostomy Tube": 1.15,
    "Chest Drainage Catheter": 0.9
}


def main():

    DATA_DIR.mkdir(exist_ok=True)

    # Generate unique batch IDs
    batch_ids = np.array([
        f"BATCH-{i:04d}"
        for i in range(1, NUM_BATCHES + 1)
    ])

    # Assign one product to each batch
    batch_products = RNG.choice(
        PRODUCTS,
        NUM_BATCHES
    )

    # Assign one production line to each batch
    batch_lines = RNG.choice(
        LINES,
        NUM_BATCHES
    )

    # Assign one manufacturing date to each batch
    batch_dates = (
        START
        + RNG.integers(0, 365, size=NUM_BATCHES).astype(
            "timedelta64[D]"
        )
    )

    # Repeat batch information for individual inspections
    batch_id = np.repeat(batch_ids, BATCH_SIZE)

    product = np.repeat(
        batch_products,
        BATCH_SIZE
    )

    line = np.repeat(
        batch_lines,
        BATCH_SIZE
    )

    dates = np.repeat(
        batch_dates,
        BATCH_SIZE
    )

    # Extract month information
    months = (
        dates.astype("datetime64[M]")
        - START.astype("datetime64[M]")
    ).astype(int)

    # Calculate defect probability
    rate = np.full(N, BASE_RATE, dtype=float)

    rate *= np.vectorize(LINE_FACTOR.get)(line)

    rate *= np.vectorize(PRODUCT_FACTOR.get)(product)

    # Simulate a quality incident on Line D
    # during July and August
    spike = (
        (line == "Line D")
        & np.isin(months, [6, 7])
    )

    rate[spike] *= 2.2

    rate = np.clip(rate, 0.0, 0.5)

    # Determine inspection results
    fail = RNG.random(N) < rate

    # Assign defect categories to failed inspections
    defect_type = np.where(
        fail,
        RNG.choice(
            DEFECT_TYPES,
            N,
            p=DEFECT_WEIGHTS
        ),
        None
    )

    # Assign severity
    severity = np.where(
        fail,
        RNG.choice(
            SEVERITIES,
            N,
            p=SEV_WEIGHTS
        ),
        None
    )

    # Create inspection dataset
    df = pd.DataFrame({

        "inspection_id": np.arange(1, N + 1),

        "batch_id": batch_id,

        "date": pd.to_datetime(dates),

        "production_line": line,

        "product_model": product,

        "status": np.where(
            fail,
            "Fail",
            "Pass"
        ),

        "defect_type": defect_type,

        "severity": severity

    })

    # Sort records by manufacturing date
    df = (
        df.sort_values("date")
        .reset_index(drop=True)
    )

    # Save CSV dataset
    df.to_csv(OUT, index=False)

    # Display results
    print("\n====================================")
    print(" STERIMED QUALITY DATA GENERATOR")
    print("====================================")

    print(f"\nTotal inspections: {len(df):,}")

    print(f"Total batches: {NUM_BATCHES:,}")

    print(f"Batch size: {BATCH_SIZE}")

    print(f"\nSaved dataset: {OUT}")

    print(
        f"\nOverall defect rate: {fail.mean():.2%}"
    )

    print("\nProduct distribution:")

    print(df["product_model"].value_counts())

    print("\nProduction line distribution:")

    print(df["production_line"].value_counts())

    print("\nDefect distribution:")

    print(df["defect_type"].value_counts())

    print("\nSeverity distribution:")

    print(df["severity"].value_counts())

    print("\nBatch sample:")

    print(
        df[
            [
                "batch_id",
                "product_model",
                "production_line",
                "date"
            ]
        ].drop_duplicates("batch_id").head(5)
    )

    print("\nDataset generated successfully!")


if __name__ == "__main__":
    main()