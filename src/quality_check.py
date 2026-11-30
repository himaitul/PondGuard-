
from pathlib import Path
import pandas as pd

DATASET_DIR = Path(__file__).resolve().parent.parent / "datasets"

for file_path in sorted(DATASET_DIR.glob("*.csv")):
    df = pd.read_csv(file_path, low_memory=False)

    print("\n" + "=" * 55)
    print("FILE:", file_path.name)

    for column in df.columns:
        name = str(column).lower()
        values = pd.to_numeric(df[column], errors="coerce").dropna()

        if "temperature" in name:
            print(f"\nTemperature: {column}")
            print("Below 0:", (values < 0).sum())
            print("Above 50:", (values > 50).sum())
            print("-127 readings:", (values == -127).sum())

        elif "dissolved oxygen" in name or "disolved oxygen" in name:
            print(f"\nDissolved Oxygen: {column}")
            print("Zero readings:", (values == 0).sum())
            print("Above 20 (review):", (values > 20).sum())

        elif name.strip() in ["ph", "p_h"]:
            print(f"\npH: {column}")
            print("Below 0:", (values < 0).sum())
            print("Above 14:", (values > 14).sum())

print("\nQUALITY CHECK COMPLETED")
