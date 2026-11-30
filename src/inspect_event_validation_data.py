
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

raw_path = BASE_DIR / "datasets" / "IoTPond3.csv"
episode_path = BASE_DIR / "outputs" / "gap_validated_low_do_episodes.csv"

# Inspect raw sensor dataset
print("\n==============================================")
print("RAW SENSOR DATASET")
print("==============================================")

raw = pd.read_csv(raw_path)

print("Rows:", len(raw))
print("Columns:")
print(raw.columns.tolist())

print("\nFirst 5 rows:")
print(raw.head().to_string())

print("\nData types:")
print(raw.dtypes.to_string())

# Inspect episode dataset
print("\n==============================================")
print("VALIDATED LOW-DO EPISODES")
print("==============================================")

episodes = pd.read_csv(episode_path)

print("Rows:", len(episodes))
print("Columns:")
print(episodes.columns.tolist())

print("\nFirst 5 rows:")
print(episodes.head().to_string())

print("\nData types:")
print(episodes.dtypes.to_string())
