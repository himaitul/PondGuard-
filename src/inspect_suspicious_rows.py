
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

ponds = [
    "IoTpond1.csv",
    "IoTPond3.csv",
    "IoTPond4.csv",
    "IoTPond9.csv",
    "IoTPond10.csv",
    "IoTPond11.csv",
    "IoTPond12.csv",
]

for filename in ponds:
    path = DATASET_DIR / filename

    if not path.exists():
        continue

    df = pd.read_csv(path, low_memory=False)

    print("\n" + "=" * 60)
    print("FILE:", filename)

    do_col = next(
        (c for c in df.columns
         if "dissolved oxygen" in c.lower()
         or "disolved oxygen" in c.lower()),
        None
    )

    temp_col = next(
        (c for c in df.columns if "temperature" in c.lower()),
        None
    )

    ph_col = next(
        (c for c in df.columns if c.strip().lower() == "ph"),
        None
    )

    suspicious = pd.Series(False, index=df.index)

    if do_col:
        do = pd.to_numeric(df[do_col], errors="coerce")
        suspicious |= (do == 0) | (do > 20)

    if temp_col:
        temp = pd.to_numeric(df[temp_col], errors="coerce")
        suspicious |= (temp <= 0)

    if ph_col:
        ph = pd.to_numeric(df[ph_col], errors="coerce")
        suspicious |= (ph < 0) | (ph > 14)

    selected_columns = [
        c for c in df.columns
        if c.lower() in [
            "created_at", "date", "datetime", "entry_id"
        ]
        or c in [do_col, temp_col, ph_col]
    ]

    print("Suspicious rows:", suspicious.sum())
    print("\nFirst 5 suspicious rows:")

    print(
        df.loc[suspicious, selected_columns]
        .head(5)
        .to_string(index=False)
    )

print("\nINSPECTION COMPLETED")
