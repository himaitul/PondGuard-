
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

raw = pd.read_csv(BASE_DIR / "datasets" / "IoTPond3.csv")
episodes = pd.read_csv(
    OUTPUT_DIR / "gap_validated_low_do_episodes.csv"
)

raw["timestamp"] = pd.to_datetime(
    raw["created_at"].str.replace(" CET", "", regex=False),
    errors="coerce"
)

raw["DO"] = pd.to_numeric(
    raw["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

raw = raw.dropna(subset=["timestamp", "DO"])
raw = raw.sort_values("timestamp").reset_index(drop=True)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"], errors="coerce"
)

episodes["end_time"] = pd.to_datetime(
    episodes["end_time"], errors="coerce"
)

results = []

for _, episode in episodes.iterrows():

    readings = raw[
        (raw["timestamp"] >= episode["start_time"])
        & (raw["timestamp"] <= episode["end_time"])
    ].copy().reset_index(drop=True)

    count = 0
    activation_time = None
    activation_do = None

    for i in range(len(readings)):

        if i > 0:
            gap = (
                readings.loc[i, "timestamp"]
                - readings.loc[i - 1, "timestamp"]
            ).total_seconds()
        else:
            gap = 0

        if (
            readings.loc[i, "DO"] < 2
            and (i == 0 or 0 < gap <= 60)
        ):
            count += 1
        elif readings.loc[i, "DO"] < 2:
            count = 1
        else:
            count = 0

        if count >= 5:
            activation_time = readings.loc[i, "timestamp"]
            activation_do = readings.loc[i, "DO"]
            break

    if activation_time is not None:
        delay = (
            activation_time - episode["start_time"]
        ).total_seconds()
    else:
        delay = None

    results.append({
        "episode_start": episode["start_time"],
        "severity": episode["severity"],
        "activation_time": activation_time,
        "activation_DO": activation_do,
        "activation_delay_seconds": delay,
        "override_activated": activation_time is not None
    })

result = pd.DataFrame(results)

print("\n==============================================")
print("OVERRIDE ACTIVATION TIMING")
print("==============================================")

print("Total episodes:", len(result))
print(
    "Override activated:",
    result["override_activated"].sum()
)

print("\nACTIVATION DELAY (SECONDS)")
print(
    result["activation_delay_seconds"]
    .dropna()
    .describe()
    .round(2)
)

print("\nSEVERITY-WISE ACTIVATION")

print(
    result.groupby("severity")[
        "activation_delay_seconds"
    ].agg(["count", "mean", "median", "min", "max"]).round(2)
)

output_path = OUTPUT_DIR / "override_activation_timing.csv"
result.to_csv(output_path, index=False)

print("\nSaved:", output_path)
print("ANALYSIS COMPLETED")
