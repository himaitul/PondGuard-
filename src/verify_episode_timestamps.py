
from pathlib import Path
import pandas as pd

# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_FILE = BASE_DIR / "datasets" / "IoTpond3.csv"
EPISODE_FILE = BASE_DIR / "outputs" / "persistent_do_episodes_by_time.csv"

# ==========================================
# LOAD ORIGINAL DATASET
# ==========================================

df = pd.read_csv(DATASET_FILE)

# Remove CET and parse original timestamps
df["created_at"] = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df = df.dropna(subset=["created_at"])

print("\nORIGINAL DATASET TIMESTAMP RANGE")
print("=" * 55)

print("Total valid timestamps:", len(df))
print("First timestamp:", df["created_at"].min())
print("Last timestamp:", df["created_at"].max())

# ==========================================
# LOAD EPISODE FILE
# ==========================================

episodes = pd.read_csv(EPISODE_FILE)

episodes["start_time"] = pd.to_datetime(
    episodes["start_time"],
    errors="coerce"
)

episodes["end_time"] = pd.to_datetime(
    episodes["end_time"],
    errors="coerce"
)

print("\nEPISODE TIMESTAMP RANGE")
print("=" * 55)

print("Total episodes:", len(episodes))
print("First episode:", episodes["start_time"].min())
print("Last episode:", episodes["end_time"].max())

# ==========================================
# CHECK EPISODE START TIMES
# ==========================================

original_timestamps = set(df["created_at"])

episodes["start_exists_in_original"] = (
    episodes["start_time"].isin(original_timestamps)
)

episodes["end_exists_in_original"] = (
    episodes["end_time"].isin(original_timestamps)
)

print("\nTIMESTAMP MATCHING")
print("=" * 55)

print(
    "Episode starts found in original:",
    episodes["start_exists_in_original"].sum()
)

print(
    "Episode ends found in original:",
    episodes["end_exists_in_original"].sum()
)

print(
    "Episode starts NOT found:",
    (~episodes["start_exists_in_original"]).sum()
)

# ==========================================
# SHOW INVALID EPISODES
# ==========================================

invalid = episodes[
    (~episodes["start_exists_in_original"]) |
    (~episodes["end_exists_in_original"])
]

print("\nINVALID OR UNMATCHED EPISODES")
print("=" * 55)

if invalid.empty:
    print("All episode timestamps match original dataset.")

else:
    print(
        invalid[
            ["start_time", "end_time", "period",
             "start_exists_in_original",
             "end_exists_in_original"]
        ].to_string(index=False)
    )

# ==========================================
# CHECK OUT-OF-RANGE DATES
# ==========================================

start = df["created_at"].min()
end = df["created_at"].max()

outside = episodes[
    (episodes["start_time"] < start) |
    (episodes["start_time"] > end) |
    (episodes["end_time"] < start) |
    (episodes["end_time"] > end)
]

print("\nEPISODES OUTSIDE ORIGINAL DATE RANGE")
print("=" * 55)

print("Outside episodes:", len(outside))

if not outside.empty:
    print(
        outside[
            ["start_time", "end_time", "readings"]
        ].to_string(index=False)
    )

print("\nTIMESTAMP VERIFICATION COMPLETED")
