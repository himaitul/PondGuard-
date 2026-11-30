
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "outputs"

FILE = OUTPUT_DIR / "persistent_do_episodes_by_time.csv"

df = pd.read_csv(FILE)

df["start_time"] = pd.to_datetime(
    df["start_time"],
    errors="coerce"
)

df["end_time"] = pd.to_datetime(
    df["end_time"],
    errors="coerce"
)

df["date"] = df["start_time"].dt.date
df["hour"] = df["start_time"].dt.hour

print("\nPERSISTENT EPISODE VERIFICATION")
print("=" * 50)

print("\nTotal episodes:", len(df))

print("\nDATE RANGE")
print("Start:", df["start_time"].min())
print("End:", df["start_time"].max())

print("\nDATE DISTRIBUTION")
print(df["date"].value_counts().sort_index().to_string())

print("\nHOUR DISTRIBUTION")
print(df["hour"].value_counts().sort_index().to_string())

print("\nTIME PERIOD COUNTS")
print(df["period"].value_counts().to_string())

print("\nMAXIMUM GAP CHECK")
print(df["maximum_gap_seconds"].describe().round(2))

print("\nEPISODES WITH GAP ABOVE 60 SECONDS")
print(
    df[df["maximum_gap_seconds"] > 60][
        ["start_time", "end_time", "readings",
         "maximum_gap_seconds"]
    ].to_string(index=False)
)

print("\nFIRST 15 EPISODES")
print(
    df.head(15)[
        ["start_time", "end_time", "period",
         "duration_minutes", "readings"]
    ].to_string(index=False)
)

print("\nVERIFICATION COMPLETED")
