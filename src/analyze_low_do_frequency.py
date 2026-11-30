
from pathlib import Path
import pandas as pd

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

segment["hour"] = segment["timestamp"].dt.hour

segment["period"] = segment["hour"].apply(
    lambda h: "Day" if 6 <= h < 18 else "Night"
)

do_column = "Dissolved Oxygen(g/ml)"

print("\nLOW DO FREQUENCY ANALYSIS")

for threshold in [1, 2, 4]:

    print(f"\nDO BELOW {threshold}")

    result = segment.groupby("period")[do_column].agg(
        total_readings="count",
        low_readings=lambda x: (x < threshold).sum()
    )

    result["percentage"] = (
        result["low_readings"] /
        result["total_readings"] * 100
    )

    print(result.round(2).to_string())

print("\nANALYSIS COMPLETED")
