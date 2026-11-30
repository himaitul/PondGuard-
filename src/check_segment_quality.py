
from pathlib import Path
import pandas as pd
import numpy as np

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

df = pd.read_csv(
    DATASET_DIR / "IoTPond3.csv",
    low_memory=False
)

raw = df["created_at"].astype("string").str.strip()
cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

df["timestamp"] = pd.to_datetime(
    cleaned,
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()
df["segment"] = (df["gap_seconds"] > 300).cumsum()

segment = df[df["segment"] == 31].copy()

sensor_columns = [
    "Temperature(C)",
    "Dissolved Oxygen(g/ml)",
    "PH",
    "Turbidity(NTU)",
    "Ammonia(g/ml)",
    "Nitrate(g/ml)"
]

print("\nSENSOR DATA QUALITY CHECK")

for column in sensor_columns:

    values = pd.to_numeric(
        segment[column],
        errors="coerce"
    )

    infinite_count = np.isinf(values).sum()

    clean_values = values.replace(
        [np.inf, -np.inf],
        np.nan
    ).dropna()

    print("\n" + "=" * 45)
    print("SENSOR:", column)

    print("Total readings:", len(values))
    print("Missing values:", values.isna().sum())
    print("Infinite values:", infinite_count)
    print("Valid readings:", len(clean_values))

    if len(clean_values) > 0:
        print("\nMinimum:", clean_values.min())
        print("Median:", clean_values.median())
        print("Maximum:", clean_values.max())

        print("\nPercentiles:")
        print(clean_values.quantile(
            [0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]
        ).to_string())

print("\nQUALITY CHECK COMPLETED")
