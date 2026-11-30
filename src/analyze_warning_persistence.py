
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
FILE = BASE_DIR / "outputs" / "quality_matched_non_event_comparisons.csv"

df = pd.read_csv(FILE)

df["timestamp"] = pd.to_datetime(df["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

MAX_GAP_SECONDS = 60

print("\n==============================================")
print("NON-EVENT WARNING PERSISTENCE ANALYSIS")
print("==============================================")

all_results = []

for threshold in [1, 2, 3]:

    data = df.copy()

    data["warning"] = data["do_drop"] >= threshold

    data["provisional"] = (
        data["current_rapid_change"].fillna(False)
        | data["previous_rapid_change"].fillna(False)
        | data["current_suspected_spike"].fillna(False)
        | data["previous_suspected_spike"].fillna(False)
    )

    data["warning_type"] = "NO_WARNING"

    data.loc[
        data["warning"] & ~data["provisional"],
        "warning_type"
    ] = "CONFIRMED"

    data.loc[
        data["warning"] & data["provisional"],
        "warning_type"
    ] = "PROVISIONAL"

    # A sequence breaks when:
    # 1. Current row is not a warning
    # 2. Previous row is not a warning
    # 3. Timestamp gap exceeds 60 seconds
    gap = data["timestamp"].diff().dt.total_seconds()

    previous_warning = data["warning"].shift(
        fill_value=False
    )

    previous_type = data["warning_type"].shift(
        fill_value="NO_WARNING"
    )

    previous_provisional = (
        data["provisional"].shift(fill_value=False)
    )

    data["new_group"] = (
        ~data["warning"]
        | ~previous_warning
        | (gap > MAX_GAP_SECONDS)
        | (data["warning_type"] != previous_type)
    )

    data["group_id"] = data["new_group"].cumsum()

    warning_rows = data[data["warning"]].copy()

    groups = (
        warning_rows.groupby("group_id")
        .agg(
            signals=("warning", "size"),
            start_time=("timestamp", "min"),
            end_time=("timestamp", "max"),
            warning_type=("warning_type", "first"),
        )
        .reset_index()
    )

    groups["duration_seconds"] = (
        groups["end_time"] - groups["start_time"]
    ).dt.total_seconds()

    print(f"\nTHRESHOLD >= {threshold}")
    print("Total warning signals:", len(warning_rows))
    print("Warning groups:", len(groups))

    for required in [1, 2, 3, 5]:

        persistent = groups[
            groups["signals"] >= required
        ]

        confirmed = persistent[
            persistent["warning_type"] == "CONFIRMED"
        ]

        provisional = persistent[
            persistent["warning_type"] == "PROVISIONAL"
        ]

        print(f"\nMinimum consecutive warnings: {required}")
        print("Persistent groups:", len(persistent))
        print("Confirmed groups:", len(confirmed))
        print("Provisional groups:", len(provisional))

        all_results.append({
            "threshold": threshold,
            "minimum_consecutive": required,
            "persistent_groups": len(persistent),
            "confirmed_groups": len(confirmed),
            "provisional_groups": len(provisional),
        })

        persistent.to_csv(
            BASE_DIR / "outputs" /
            f"persistent_non_event_t{threshold}_n{required}.csv",
            index=False
        )

summary = pd.DataFrame(all_results)

summary.to_csv(
    BASE_DIR / "outputs" /
    "non_event_persistence_summary.csv",
    index=False
)

print("\n==============================================")
print("FINAL PERSISTENCE SUMMARY")
print("==============================================")

print(summary.to_string(index=False))

print("\nANALYSIS COMPLETED")
