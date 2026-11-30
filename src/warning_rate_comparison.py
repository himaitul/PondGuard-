
"""
PondGuard Warning Rate Comparison

Compares warning rates inside and outside
pre-episode windows.

This is descriptive analysis, not a
validated predictive performance test.
"""

from pathlib import Path
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

INPUT_FILE = OUTPUT_DIR / "warning_window_analysis.csv"

OUTPUT_FILE = OUTPUT_DIR / "warning_rate_comparison.csv"


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_csv(INPUT_FILE)

    pre = df[
        df["window_group"] == "PRE_EPISODE_WINDOW"
    ]

    outside = df[
        df["window_group"] == "OUTSIDE_PRE_EPISODE_WINDOWS"
    ]

    if len(pre) != 1 or len(outside) != 1:
        raise ValueError("Expected exactly two window groups")

    pre = pre.iloc[0]
    outside = outside.iloc[0]

    pre_rate = float(
        pre["warning_reading_rate_percent"]
    )

    outside_rate = float(
        outside["warning_reading_rate_percent"]
    )

    difference = pre_rate - outside_rate

    rate_ratio = (
        pre_rate / outside_rate
        if outside_rate > 0
        else None
    )

    results = pd.DataFrame([{

        "pre_episode_warning_rate_percent": round(
            pre_rate, 2
        ),

        "outside_episode_warning_rate_percent": round(
            outside_rate, 2
        ),

        "absolute_difference_percentage_points": round(
            difference, 2
        ),

        "warning_rate_ratio": (
            round(rate_ratio, 3)
            if rate_ratio is not None
            else None
        ),

        "pre_episode_warning_readings": int(
            pre["warning_readings"]
        ),

        "outside_episode_warning_readings": int(
            outside["warning_readings"]
        ),

        "pre_episode_accepted_readings": int(
            pre["accepted_readings"]
        ),

        "outside_episode_accepted_readings": int(
            outside["accepted_readings"]
        )
    }])

    results.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n========== WARNING RATE COMPARISON ==========")

    print(results.to_string(index=False))

    print("\nInterpretation:")

    if difference > 0:
        print(
            "Warning rate is higher inside pre-episode windows."
        )
    elif difference < 0:
        print(
            "Warning rate is higher outside pre-episode windows."
        )
    else:
        print(
            "Warning rates are equal."
        )

    print("\nResults saved:", OUTPUT_FILE)

    print("\nIMPORTANT:")
    print(
        "This is descriptive comparison only. "
        "No statistical significance or predictive accuracy "
        "is claimed."
    )

    print("\nPASS: Warning rate comparison completed")


if __name__ == "__main__":
    main()
