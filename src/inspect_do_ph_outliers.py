
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

df = pd.read_csv(
    DATASET_DIR / "IoTPond3.csv",
    low_memory=False
)

raw = df["created_at"].astype("string").str.strip()
cleaned = raw.str.replace(r"\s+CET$", "", regex=True)

df["timestamp"] = pd.to_datetime(
    cleaned,
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

df = df.dropna(subset=["timestamp"])
df = df.sort_values("timestamp").reset_index(drop=True)

df["gap_seconds"] = df["timestamp"].diff().dt.total_seconds()
df["segment"] = (df["gap_seconds"] > 300).cumsum()

segment = df[df["segment"] == 31].copy()

do_col = "Dissolved Oxygen(g/ml)"
ph_col = "PH"

high_do = segment[segment[do_col] > 20]
low_do = segment[segment[do_col] < 1]
low_ph = segment[segment[ph_col] < 7]

print("\nDO ABOVE 20")
print("Total:", len(high_do))
print(high_do[
    ["created_at", "entry_id", do_col, "Temperature(C)", ph_col]
].head(15).to_string(index=False))

print("\nDO BELOW 1")
print("Total:", len(low_do))
print(low_do[
    ["created_at", "entry_id", do_col, "Temperature(C)", ph_col]
].head(15).to_string(index=False))

print("\nPH BELOW 7")
print("Total:", len(low_ph))
print(low_ph[
    ["created_at", "entry_id", do_col, "Temperature(C)", ph_col]
].head(15).to_string(index=False))

print("\nOUTLIER INSPECTION COMPLETED")
