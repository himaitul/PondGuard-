
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

FILE = OUTPUT_DIR / "quality_matched_non_event_comparisons.csv"

print("\nLOADING NON-EVENT COMPARISONS...")

df = pd.read_csv(FILE)

# Identify readings that need rechecking
df["provisional"] = (
    df["current_rapid_change"].fillna(False)
    | df["previous_rapid_change"].fillna(False)
    | df["current_suspected_spike"].fillna(False)
    | df["previous_suspected_spike"].fillna(False)
)

df["warning_type"] = df["provisional"].map({
    True: "PROVISIONAL_WARNING",
    False: "CONFIRMED_WARNING"
})

print("\nTOTAL NON-EVENT COMPARISONS:", len(df))

results = []

for threshold in [1, 2, 3]:

    warnings = df[df["do_drop"] >= threshold].copy()

    confirmed = warnings[
        warnings["warning_type"] == "CONFIRMED_WARNING"
    ]

    provisional = warnings[
        warnings["warning_type"] == "PROVISIONAL_WARNING"
    ]

    total = len(warnings)

    confirmed_pct = (
        len(confirmed) / len(df) * 100
    )

    provisional_pct = (
        len(provisional) / len(df) * 100
    )

    total_pct = total / len(df) * 100

    print("\n==============================================")
    print(f"THRESHOLD >= {threshold}")
    print("==============================================")

    print("Total warnings:", total)
    print("Confirmed warnings:", len(confirmed))
    print("Provisional warnings:", len(provisional))

    print(f"Warning comparison rate: {total_pct:.2f}%")
    print(f"Confirmed comparison rate: {confirmed_pct:.2f}%")
    print(f"Provisional comparison rate: {provisional_pct:.2f}%")

    print("\nConfirmed quality flags:")
    print(confirmed["current_quality_flag"].value_counts().to_string())

    print("\nProvisional quality flags:")
    print(provisional["current_quality_flag"].value_counts().to_string())

    results.append({
        "threshold": threshold,
        "total_comparisons": len(df),
        "total_warnings": total,
        "confirmed_warnings": len(confirmed),
        "provisional_warnings": len(provisional),
        "warning_comparison_rate_percent": round(total_pct, 2),
        "confirmed_comparison_rate_percent": round(
            confirmed_pct, 2
        ),
        "provisional_comparison_rate_percent": round(
            provisional_pct, 2
        ),
    })

    warnings.to_csv(
        OUTPUT_DIR /
        f"non_event_warning_details_threshold_{threshold}.csv",
        index=False
    )

summary = pd.DataFrame(results)

summary.to_csv(
    OUTPUT_DIR / "non_event_warning_summary.csv",
    index=False
)

print("\n==============================================")
print("FINAL NON-EVENT WARNING SUMMARY")
print("==============================================")

print(summary.to_string(index=False))

print("\nFILES SAVED:")
print("- non_event_warning_summary.csv")
print("- non_event_warning_details_threshold_1.csv")
print("- non_event_warning_details_threshold_2.csv")
print("- non_event_warning_details_threshold_3.csv")

print("\nANALYSIS COMPLETED")
