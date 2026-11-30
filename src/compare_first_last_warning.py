
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

all_results = []

for threshold in [1, 2, 3]:

    path = (
        OUTPUT_DIR /
        f"warning_lead_time_threshold_{threshold}.csv"
    )

    df = pd.read_csv(path)

    df["start_time"] = pd.to_datetime(df["start_time"])
    df["first_warning_time"] = pd.to_datetime(
        df["first_warning_time"], errors="coerce"
    )
    df["last_warning_time"] = pd.to_datetime(
        df["last_warning_time"], errors="coerce"
    )

    # Calculate lead time for the last warning
    df["last_warning_lead_seconds"] = (
        df["start_time"] - df["last_warning_time"]
    ).dt.total_seconds()

    detected = df.dropna(
        subset=["first_warning_time", "last_warning_time"]
    ).copy()

    print("\n" + "=" * 55)
    print(f"THRESHOLD >= {threshold}")
    print("=" * 55)

    print("Episodes with warnings:", len(detected))

    print("\nFIRST WARNING LEAD TIME")
    print(
        detected["lead_time_seconds"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\nLAST WARNING LEAD TIME")
    print(
        detected["last_warning_lead_seconds"]
        .describe()
        .round(2)
        .to_string()
    )

    # Compare first and last warning lead times
    detected["lead_time_difference"] = (
        detected["lead_time_seconds"] -
        detected["last_warning_lead_seconds"]
    )

    print("\nWARNING WINDOW DURATION")
    print(
        detected["lead_time_difference"]
        .describe()
        .round(2)
        .to_string()
    )

    # Severity-wise last warning timing
    print("\nLAST WARNING BY SEVERITY")

    severity_summary = (
        detected.groupby("severity")
        ["last_warning_lead_seconds"]
        .agg(["count", "mean", "median", "min", "max"])
        .round(2)
    )

    print(severity_summary.to_string())

    detected["threshold"] = threshold
    all_results.append(detected)

combined = pd.concat(all_results, ignore_index=True)

output_path = (
    OUTPUT_DIR / "first_last_warning_comparison.csv"
)

combined.to_csv(output_path, index=False)

print("\n==============================================")
print("ANALYSIS COMPLETED")
print("Saved:", output_path)
