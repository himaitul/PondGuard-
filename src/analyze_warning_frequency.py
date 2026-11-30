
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

    print("\n" + "=" * 55)
    print(f"THRESHOLD >= {threshold}")
    print("=" * 55)

    print("Total episodes:", len(df))

    print("\nWARNING COUNT DISTRIBUTION")

    distribution = (
        df["warning_count"]
        .value_counts()
        .sort_index()
    )

    print(distribution.to_string())

    print("\nWARNING COUNT STATISTICS")

    print(
        df["warning_count"]
        .describe()
        .round(2)
        .to_string()
    )

    print("\nSEVERITY-WISE WARNING FREQUENCY")

    severity = (
        df.groupby("severity")["warning_count"]
        .agg(["count", "mean", "median", "min", "max"])
        .round(2)
    )

    print(severity.to_string())

    # Episode-level frequency categories
    df["warning_category"] = pd.cut(
        df["warning_count"],
        bins=[-1, 0, 1, 2, 5, float("inf")],
        labels=[
            "No warning",
            "1 warning",
            "2 warnings",
            "3-5 warnings",
            "More than 5"
        ]
    )

    print("\nWARNING CATEGORY BY SEVERITY")

    category_table = pd.crosstab(
        df["severity"],
        df["warning_category"]
    )

    print(category_table.to_string())

    df["threshold"] = threshold
    all_results.append(df)

combined = pd.concat(all_results, ignore_index=True)

output_path = (
    OUTPUT_DIR / "warning_frequency_analysis.csv"
)

combined.to_csv(output_path, index=False)

print("\n==============================================")
print("ANALYSIS COMPLETED")
print("Saved:", output_path)
