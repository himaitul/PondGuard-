
from pathlib import Path
import pandas as pd
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
EVENT_FILE = BASE_DIR / "outputs" / "do_rapid_fluctuation_pairs.csv"
OUTPUT_DIR = BASE_DIR / "outputs"

print("\nLOADING SENSOR DATA...")

df = pd.read_csv(DATASET_FILE)
events = pd.read_csv(EVENT_FILE)

# Parse timestamps
df["created_at"] = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

events["start_time"] = pd.to_datetime(
    events["start_time"]
)

events["return_time"] = pd.to_datetime(
    events["return_time"]
)

# Convert measurements
df["DO"] = pd.to_numeric(
    df["Dissolved Oxygen(g/ml)"],
    errors="coerce"
)

df["Temperature"] = pd.to_numeric(
    df["Temperature(C)"],
    errors="coerce"
)

df["pH"] = pd.to_numeric(
    df["PH"],
    errors="coerce"
)

df = df.dropna(
    subset=["created_at", "DO"]
).sort_values("created_at").reset_index(drop=True)

# Calculate time gap
df["time_gap_seconds"] = (
    df["created_at"].diff().dt.total_seconds()
)

# Classify DO state
df["DO_state"] = np.select(
    [
        df["DO"] < 0.5,
        df["DO"] > 20
    ],
    ["Low", "High"],
    default="Normal"
)

# Inspect readings around each event
all_windows = []

print("\n" + "=" * 60)
print("RAPID FLUCTUATION RAW READING VERIFICATION")
print("=" * 60)

for event_id, event in events.iterrows():

    start = event["start_time"]
    end = event["return_time"]

    window_start = start - pd.Timedelta(seconds=120)
    window_end = end + pd.Timedelta(seconds=120)

    window = df[
        (df["created_at"] >= window_start) &
        (df["created_at"] <= window_end)
    ].copy()

    window.insert(0, "event_id", event_id + 1)

    window["event_type"] = (
        event["first_event"] + " -> " +
        event["second_event"]
    )

    window["relative_to_first_event_seconds"] = (
        window["created_at"] - start
    ).dt.total_seconds()

    all_windows.append(window)

    print(f"\nEVENT {event_id + 1}")
    print("Transition:", event["first_event"],
          "->", event["second_event"])
    print("First event:", start)
    print("Return event:", end)

    print(
        window[
            [
                "created_at",
                "DO",
                "DO_state",
                "time_gap_seconds",
                "Temperature",
                "pH"
            ]
        ].to_string(index=False)
    )

# Combine all event windows
if all_windows:
    result = pd.concat(
        all_windows,
        ignore_index=True
    )

    result = result.drop_duplicates(
        subset=["event_id", "created_at"]
    )

    output_file = (
        OUTPUT_DIR /
        "rapid_fluctuation_raw_windows.csv"
    )

    result.to_csv(
        output_file,
        index=False
    )

    print("\nTOTAL INSPECTED READINGS:", len(result))
    print("SAVED:", output_file.name)

print("\nRAW READING VERIFICATION COMPLETED")
