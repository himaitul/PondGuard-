
from pathlib import Path
import pandas as pd

# Dataset location
DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"
DATASET_FILE = DATASET_DIR / "IoTpond3.csv"

# Load original dataset
df = pd.read_csv(DATASET_FILE)

print("\nTIMESTAMP FORMAT INSPECTION")
print("=" * 50)

print("\nTotal rows:", len(df))

print("\nOriginal timestamp column:")
print(df["created_at"].head(20).to_string(index=False))

print("\nLast 20 timestamps:")
print(df["created_at"].tail(20).to_string(index=False))

# Show different timestamp patterns
print("\nUNIQUE TIMESTAMP PATTERNS")
print("=" * 50)

for value in df["created_at"].dropna().astype(str).unique()[:30]:
    print(value)

# Parse timestamps using mixed format
parsed = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="mixed",
    errors="coerce",
    dayfirst=False
)

print("\nTIMESTAMP PARSING CHECK")
print("=" * 50)

print("Successfully parsed:", parsed.notna().sum())
print("Failed to parse:", parsed.isna().sum())

print("\nFirst 20 parsed timestamps:")
print(parsed.head(20).to_string(index=False))

print("\nLast 20 parsed timestamps:")
print(parsed.tail(20).to_string(index=False))

# Compare dayfirst=True
parsed_dayfirst = pd.to_datetime(
    df["created_at"].astype(str).str.replace(
        " CET", "", regex=False
    ),
    format="mixed",
    errors="coerce",
    dayfirst=True
)

comparison = pd.DataFrame({
    "original": df["created_at"],
    "dayfirst_false": parsed,
    "dayfirst_true": parsed_dayfirst
})

print("\nDATE INTERPRETATION COMPARISON")
print("=" * 50)
print(comparison.head(30).to_string(index=False))

print("\nINSPECTION COMPLETED")

