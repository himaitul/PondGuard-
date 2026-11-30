
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
FILE = BASE_DIR / "outputs" / "filtered_early_warning_episode_details.csv"

df = pd.read_csv(FILE)
df = df[df["valid_2min"] == True].copy()

# A warning is provisional if either reading has rapid change
df["provisional"] = (
    df["start_rapid_change"].fillna(False).astype(bool)
    |
    df["previous_rapid_change"].fillna(False).astype(bool)
)

df["warning_type"] = df["provisional"].map({
    True: "PROVISIONAL_WARNING",
    False: "CONFIRMED_WARNING"
})

all_results = []

print("\n==============================================")
print("CORRECTED WARNING CLASSIFICATION")
print("==============================================")

for threshold in [1, 2, 3]:

    warnings = df[df["drop_2min"] >= threshold].copy()

    confirmed = warnings[
        warnings["warning_type"] == "CONFIRMED_WARNING"
    ]

    provisional = warnings[
        warnings["warning_type"] == "PROVISIONAL_WARNING"
    ]

    print(f"\nTHRESHOLD >= {threshold}")
    print("Total warnings:", len(warnings))
    print("Confirmed:", len(confirmed))
    print("Provisional:", len(provisional))

    print("\nConfirmed severity:")
    print(confirmed["severity"].value_counts().to_string())

    print("\nProvisional severity:")
    print(provisional["severity"].value_counts().to_string())

    print("\nProvisional warning percentages:")
    percentage = (
        len(provisional) / len(warnings) * 100
        if len(warnings) else 0
    )
    print(f"{percentage:.2f}%")

    all_results.append({
        "threshold": threshold,
        "total_warnings": len(warnings),
        "confirmed": len(confirmed),
        "provisional": len(provisional),
        "confirmed_critical": (
            confirmed["severity"] == "Critical"
        ).sum(),
        "provisional_critical": (
            provisional["severity"] == "Critical"
        ).sum(),
    })

    warnings.to_csv(
        BASE_DIR / "outputs" /
        f"corrected_warning_details_threshold_{threshold}.csv",
        index=False
    )

summary = pd.DataFrame(all_results)

summary.to_csv(
    BASE_DIR / "outputs" /
    "corrected_warning_summary.csv",
    index=False
)

print("\n==============================================")
print("CORRECTED FINAL SUMMARY")
print("==============================================")
print(summary.to_string(index=False))

print("\nANALYSIS COMPLETED")
