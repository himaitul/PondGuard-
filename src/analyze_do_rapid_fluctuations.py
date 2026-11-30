
from pathlib import Path
import pandas as pd

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

LOW_DO = 0.5
HIGH_DO = 20
MAX_GAP = 60
MAX_FLIP_TIME = 300  # 5 minutes

# ==========================================
# LOAD DATA
# ==========================================

print("\nLOADING SENSOR DATA...")

df = pd.read_csv(DATASET_FILE)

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
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

# ==========================================
# IDENTIFY DO STATES
# ==========================================

df["time_gap"] = (
    df["created_at"].diff().dt.total_seconds()
)

df["state"] = "Normal"

df.loc[df["DO"] < LOW_DO, "state"] = "Low"
df.loc[df["DO"] > HIGH_DO, "state"] = "High"

df["previous_state"] = df["state"].shift(1)
df["previous_DO"] = df["DO"].shift(1)

df["previous_temperature"] = (
    df["Temperature"].shift(1)
)

df["previous_pH"] = df["pH"].shift(1)

valid_gap = (
    (df["time_gap"] > 0) &
    (df["time_gap"] <= MAX_GAP)
)

# ==========================================
# IDENTIFY EXTREME TRANSITIONS
# ==========================================

high_to_low = (
    (df["previous_state"] == "High") &
    (df["state"] == "Low")
)

low_to_high = (
    (df["previous_state"] == "Low") &
    (df["state"] == "High")
)

events = df[
    valid_gap & (high_to_low | low_to_high)
].copy()

events["event_type"] = "High_to_Low"

events.loc[
    low_to_high.loc[events.index],
    "event_type"
] = "Low_to_High"

events = events.sort_values(
    "created_at"
).reset_index(drop=True)

print("\nTOTAL EXTREME TRANSITIONS:", len(events))

# ==========================================
# PAIR RAPID OPPOSITE TRANSITIONS
# ==========================================

paired_events = []
used_events = set()

for i in range(len(events)):

    if i in used_events:
        continue

    first = events.iloc[i]

    for j in range(i + 1, len(events)):

        if j in used_events:
            continue

        second = events.iloc[j]

        time_difference = (
            second["created_at"] -
            first["created_at"]
        ).total_seconds()

        if time_difference > MAX_FLIP_TIME:
            break

        opposite = (
            first["event_type"] !=
            second["event_type"]
        )

        if opposite:

            paired_events.append({
                "first_event": first["event_type"],
                "second_event": second["event_type"],
                "start_time": first["created_at"],
                "return_time": second["created_at"],
                "time_difference_seconds": time_difference,
                "first_DO": first["DO"],
                "second_DO": second["DO"],
                "first_temperature": first["Temperature"],
                "second_temperature": second["Temperature"],
                "temperature_change": (
                    second["Temperature"] -
                    first["Temperature"]
                ),
                "first_pH": first["pH"],
                "second_pH": second["pH"],
                "pH_change": (
                    second["pH"] - first["pH"]
                )
            })

            used_events.add(i)
            used_events.add(j)
            break

paired_df = pd.DataFrame(paired_events)

# ==========================================
# SUMMARY
# ==========================================

print("\n" + "=" * 60)
print("RAPID DO FLUCTUATION ANALYSIS")
print("=" * 60)

print("\nSUMMARY")

print("Total transitions:", len(events))
print("Rapid opposite-transition pairs:", len(paired_df))

if not paired_df.empty:

    print(
        "Average return time:",
        round(
            paired_df["time_difference_seconds"].mean(),
            2
        ),
        "seconds"
    )

    print(
        "Fastest return time:",
        paired_df["time_difference_seconds"].min(),
        "seconds"
    )

    print(
        "Longest return time:",
        paired_df["time_difference_seconds"].max(),
        "seconds"
    )

    print(
        "Average absolute temperature change:",
        round(
            paired_df["temperature_change"].abs().mean(),
            4
        )
    )

    print(
        "Average absolute pH change:",
        round(
            paired_df["pH_change"].abs().mean(),
            5
        )
    )

    print("\nTOP 20 RAPID FLUCTUATION PAIRS")

    print(
        paired_df.sort_values(
            "time_difference_seconds"
        ).head(20).to_string(index=False)
    )

else:
    print("No rapid opposite-transition pairs found.")

# ==========================================
# SAVE OUTPUTS
# ==========================================

events.to_csv(
    OUTPUT_DIR / "do_extreme_transition_events.csv",
    index=False
)

paired_df.to_csv(
    OUTPUT_DIR / "do_rapid_fluctuation_pairs.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. do_extreme_transition_events.csv")
print("2. do_rapid_fluctuation_pairs.csv")

print("\nRAPID DO FLUCTUATION ANALYSIS COMPLETED")
