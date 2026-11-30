
from pathlib import Path
import pandas as pd
import numpy as np

# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

LOW_DO = 0.5
HIGH_DO = 20

MAX_GAP_SECONDS = 60

# ==========================================
# LOAD SENSOR DATA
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

for new_col, old_col in {
    "DO": "Dissolved Oxygen(g/ml)",
    "Temperature": "Temperature(C)",
    "pH": "PH"
}.items():
    df[new_col] = pd.to_numeric(
        df[old_col], errors="coerce"
    )

df = df.dropna(
    subset=["created_at", "DO"]
)

df = df.sort_values(
    "created_at"
).reset_index(drop=True)

# ==========================================
# TIME GAPS AND DO CHANGE
# ==========================================

df["time_gap_seconds"] = (
    df["created_at"].diff().dt.total_seconds()
)

df["DO_change"] = df["DO"].diff()

# Only analyze transitions between readings
# with a positive gap of at most 60 seconds.

valid_transition = (
    (df["time_gap_seconds"] > 0) &
    (df["time_gap_seconds"] <= MAX_GAP_SECONDS)
)

df["do_state"] = np.select(
    [
        df["DO"] < LOW_DO,
        df["DO"] > HIGH_DO
    ],
    [
        "Low",
        "High"
    ],
    default="Normal"
)

df["previous_state"] = df["do_state"].shift(1)

df["transition"] = (
    df["previous_state"] + "_to_" + df["do_state"]
)

df.loc[
    ~valid_transition,
    "transition"
] = "Invalid_Gap"

# ==========================================
# TRANSITION COUNTS
# ==========================================

valid_df = df[
    valid_transition
].copy()

transition_counts = (
    valid_df["transition"]
    .value_counts()
    .rename_axis("transition")
    .reset_index(name="count")
)

print("\n" + "=" * 60)
print("DO TRANSITION ANALYSIS")
print("=" * 60)

print("\nTRANSITION COUNTS")
print(transition_counts.to_string(index=False))

# ==========================================
# HIGH TO LOW AND LOW TO HIGH EVENTS
# ==========================================

high_to_low = valid_df[
    (valid_df["previous_state"] == "High") &
    (valid_df["do_state"] == "Low")
].copy()

low_to_high = valid_df[
    (valid_df["previous_state"] == "Low") &
    (valid_df["do_state"] == "High")
].copy()

# ==========================================
# TEMPERATURE AND PH COMPARISON
# ==========================================

high_to_low["Temperature_change"] = (
    high_to_low["Temperature"].diff()
)

high_to_low["pH_change"] = (
    high_to_low["pH"].diff()
)

# ==========================================
# ISOLATED SPIKES
# ==========================================

# A spike is a reading outside the threshold
# while both neighboring readings are normal.

previous_normal = (
    df["DO"].shift(1).between(LOW_DO, HIGH_DO)
)

next_normal = (
    df["DO"].shift(-1).between(LOW_DO, HIGH_DO)
)

isolated_spikes = df[
    (
        (df["DO"] < LOW_DO) |
        (df["DO"] > HIGH_DO)
    ) &
    previous_normal &
    next_normal &
    valid_transition &
    (df["time_gap_seconds"].shift(-1) > 0) &
    (df["time_gap_seconds"].shift(-1) <= MAX_GAP_SECONDS)
].copy()

# ==========================================
# CONSECUTIVE EXTREME READINGS
# ==========================================

df["extreme"] = (
    (df["DO"] < LOW_DO) |
    (df["DO"] > HIGH_DO)
)

df["extreme_group"] = (
    (~df["extreme"]) |
    (~valid_transition)
).cumsum()

extreme_groups = (
    df[df["extreme"]]
    .groupby("extreme_group")
    .agg(
        start_time=("created_at", "first"),
        end_time=("created_at", "last"),
        readings=("DO", "count"),
        minimum_DO=("DO", "min"),
        maximum_DO=("DO", "max"),
        average_DO=("DO", "mean")
    )
    .reset_index(drop=True)
)

extreme_groups = extreme_groups[
    extreme_groups["readings"] >= 2
]

# ==========================================
# SUMMARY
# ==========================================

summary = pd.DataFrame([
    {
        "measurement": "Valid transitions",
        "count": len(valid_df)
    },
    {
        "measurement": "High to Low transitions",
        "count": len(high_to_low)
    },
    {
        "measurement": "Low to High transitions",
        "count": len(low_to_high)
    },
    {
        "measurement": "Isolated extreme spikes",
        "count": len(isolated_spikes)
    },
    {
        "measurement": "Consecutive extreme groups",
        "count": len(extreme_groups)
    }
])

print("\nPATTERN SUMMARY")
print(summary.to_string(index=False))

print("\nHIGH TO LOW EXAMPLES")

if high_to_low.empty:
    print("No High to Low transitions found.")
else:
    print(
        high_to_low[
            [
                "created_at",
                "DO",
                "DO_change",
                "time_gap_seconds",
                "Temperature",
                "pH"
            ]
        ].head(15).to_string(index=False)
    )

print("\nLOW TO HIGH EXAMPLES")

if low_to_high.empty:
    print("No Low to High transitions found.")
else:
    print(
        low_to_high[
            [
                "created_at",
                "DO",
                "DO_change",
                "time_gap_seconds",
                "Temperature",
                "pH"
            ]
        ].head(15).to_string(index=False)
    )

print("\nLONGEST CONSECUTIVE EXTREME GROUPS")

print(
    extreme_groups
    .sort_values("readings", ascending=False)
    .head(10)
    .to_string(index=False)
)

# ==========================================
# SAVE OUTPUTS
# ==========================================

transition_counts.to_csv(
    OUTPUT_DIR / "do_transition_counts.csv",
    index=False
)

high_to_low.to_csv(
    OUTPUT_DIR / "do_high_to_low_events.csv",
    index=False
)

low_to_high.to_csv(
    OUTPUT_DIR / "do_low_to_high_events.csv",
    index=False
)

isolated_spikes.to_csv(
    OUTPUT_DIR / "do_isolated_spikes.csv",
    index=False
)

extreme_groups.to_csv(
    OUTPUT_DIR / "do_consecutive_extreme_groups.csv",
    index=False
)

summary.to_csv(
    OUTPUT_DIR / "do_anomaly_pattern_summary.csv",
    index=False
)

print("\nOUTPUT FILES")
print("1. do_transition_counts.csv")
print("2. do_high_to_low_events.csv")
print("3. do_low_to_high_events.csv")
print("4. do_isolated_spikes.csv")
print("5. do_consecutive_extreme_groups.csv")
print("6. do_anomaly_pattern_summary.csv")

print("\nDO ANOMALY PATTERN ANALYSIS COMPLETED")
