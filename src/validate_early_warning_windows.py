
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
EPISODE_FILE = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

WINDOWS = [1, 2, 5]
TOLERANCE_SECONDS = 10

print("\nLOADING DATA...")

df = pd.read_csv(DATA_FILE)

df["created_at"] = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df["DO"] = pd.to_numeric(
    df["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

df = df.dropna(
    subset=["created_at", "DO"]
).sort_values("created_at").reset_index(drop=True)

episodes = pd.read_csv(EPISODE_FILE)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    format="%Y-%m-%d %H:%M:%S"
)

timestamps = df["created_at"].to_numpy()

results = []

for number, episode in episodes.iterrows():

    start = episode["start_time"]

    record = {
        "episode_number": number + 1,
        "start_time": start
    }

    for minutes in WINDOWS:

        target = start - pd.Timedelta(minutes=minutes)

        position = timestamps.searchsorted(
            target.to_datetime64(),
            side="right"
        ) - 1

        if position < 0:
            record[f"actual_gap_{minutes}min"] = None
            record[f"within_tolerance_{minutes}min"] = False
            continue

        previous_time = df.iloc[position]["created_at"]

        actual_gap = (
            start - previous_time
        ).total_seconds()

        record[f"actual_gap_{minutes}min"] = actual_gap

        record[f"within_tolerance_{minutes}min"] = (
            abs(actual_gap - minutes * 60)
            <= TOLERANCE_SECONDS
        )

    results.append(record)

result_df = pd.DataFrame(results)

print("\n" + "=" * 55)
print("EARLY WARNING WINDOW VALIDATION")
print("=" * 55)

for minutes in WINDOWS:

    gap_column = f"actual_gap_{minutes}min"
    valid_column = f"within_tolerance_{minutes}min"

    valid = result_df[gap_column].dropna()

    print(f"\n{minutes}-MINUTE WINDOW")

    print("Available episodes:", len(valid))

    print(
        "Within ±10 seconds:",
        int(result_df[valid_column].sum())
    )

    if len(valid) > 0:
        print(
            "Actual lookback statistics (seconds):"
        )
        print(valid.describe().round(2).to_string())

result_df.to_csv(
    OUTPUT_DIR / "early_warning_window_validation.csv",
    index=False
)

print("\nOUTPUT FILE")
print("early_warning_window_validation.csv")

print("\nVALIDATION COMPLETED")
