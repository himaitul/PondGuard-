
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

thresholds = [1, 2, 3]

for threshold in thresholds:

    path = (
        OUTPUT_DIR /
        f"event_warning_details_threshold_{threshold}.csv"
    )

    df = pd.read_csv(path)

    print("\n" + "=" * 55)
    print(f"THRESHOLD >= {threshold}")
    print("=" * 55)

    # Detection by severity
    summary = (
        df.groupby("severity")
        .agg(
            total_episodes=("episode_number", "count"),
            detected_1=(
                "maximum_consecutive_warnings",
                lambda x: (x >= 1).sum()
            ),
            detected_2=(
                "maximum_consecutive_warnings",
                lambda x: (x >= 2).sum()
            ),
            detected_3=(
                "maximum_consecutive_warnings",
                lambda x: (x >= 3).sum()
            )
        )
        .reset_index()
    )

    for level in [1, 2, 3]:

        summary[f"detection_rate_{level}"] = (
            summary[f"detected_{level}"] /
            summary["total_episodes"] * 100
        ).round(2)

    print("\nSEVERITY-WISE DETECTION")
    print(summary.to_string(index=False))

    # Distribution of maximum consecutive warnings
    print("\nMAXIMUM CONSECUTIVE WARNING DISTRIBUTION")

    distribution = (
        df["maximum_consecutive_warnings"]
        .value_counts()
        .sort_index()
    )

    print(distribution.to_string())

    # Missed episodes under 2-warning requirement
    missed = df[
        df["maximum_consecutive_warnings"] < 2
    ]

    print("\nMISSED EPISODES WITH 2-WARNING REQUIREMENT")
    print("Total:", len(missed))

    print("\nMissed by severity:")
    print(missed["severity"].value_counts().to_string())

    print("\nMissed by period:")
    print(missed["period"].value_counts().to_string())

print("\nANALYSIS COMPLETED")
