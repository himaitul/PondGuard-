
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "outputs" /
    "early_warning_corrected_details.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs"

WINDOW = 2
THRESHOLDS = [1.0, 2.0, 3.0]

print("\nLOADING CORRECTED EARLY WARNING DATA...")

df = pd.read_csv(INPUT_FILE)

drop_column = f"drop_{WINDOW}min"
valid_column = f"valid_{WINDOW}min"

# Keep only valid 2-minute comparisons
df[valid_column] = (
    df[valid_column]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({"true": True, "false": False})
)

valid_df = df[
    (df[valid_column] == True) &
    (df[drop_column].notna())
].copy()

total_episodes = len(df)
valid_episodes = len(valid_df)
excluded_episodes = total_episodes - valid_episodes

print("\n" + "=" * 55)
print("EARLY WARNING THRESHOLD EVALUATION")
print("=" * 55)

print("Total episodes:", total_episodes)
print("Valid 2-minute comparisons:", valid_episodes)
print("Excluded episodes:", excluded_episodes)

results = []

for threshold in THRESHOLDS:

    # Positive DO decrease meeting threshold
    detected = valid_df[
        valid_df[drop_column] >= threshold
    ]

    detected_count = len(detected)

    detection_rate = (
        detected_count / valid_episodes * 100
        if valid_episodes > 0
        else 0
    )

    results.append({
        "threshold": threshold,
        "detected_episodes": detected_count,
        "not_detected_episodes": valid_episodes - detected_count,
        "detection_percentage": detection_rate,
        "average_drop_detected": (
            detected[drop_column].mean()
            if detected_count > 0
            else None
        )
    })

summary = pd.DataFrame(results)

print("\nTHRESHOLD PERFORMANCE")
print(summary.round(3).to_string(index=False))

# Severity-based detection
print("\nDETECTION BY SEVERITY")

for threshold in THRESHOLDS:

    print(f"\nDO DROP >= {threshold}")

    for severity, group in valid_df.groupby("severity"):

        detected = (
            group[drop_column] >= threshold
        ).sum()

        percentage = (
            detected / len(group) * 100
            if len(group) > 0
            else 0
        )

        print(
            f"{severity}: {detected}/{len(group)} "
            f"({percentage:.2f}%)"
        )

# Time-period detection
print("\nDETECTION BY TIME PERIOD")

for threshold in THRESHOLDS:

    print(f"\nDO DROP >= {threshold}")

    for period, group in valid_df.groupby("period"):

        detected = (
            group[drop_column] >= threshold
        ).sum()

        percentage = (
            detected / len(group) * 100
            if len(group) > 0
            else 0
        )

        print(
            f"{period}: {detected}/{len(group)} "
            f"({percentage:.2f}%)"
        )

# Save outputs
summary.to_csv(
    OUTPUT_DIR / "early_warning_threshold_summary.csv",
    index=False
)

print("\nOUTPUT FILE")
print("early_warning_threshold_summary.csv")

print("\nTHRESHOLD EVALUATION COMPLETED")
