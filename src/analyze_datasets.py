
from pathlib import Path
import pandas as pd

# Project folders
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_DIR / "datasets"

# Possible sensor column names
DO_KEYWORDS = ["dissolved oxygen", "disolved oxygen"]
TEMP_KEYWORDS = ["temperature"]
PH_KEYWORDS = ["ph"]


def find_column(columns, keywords):
    for column in columns:
        name = str(column).strip().lower()
        if any(keyword in name for keyword in keywords):
            return column
    return None


def analyze_file(file_path):
    print("\n" + "=" * 65)
    print("FILE:", file_path.name)
    print("=" * 65)

    try:
        if file_path.suffix.lower() == ".csv":
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        print("Rows:", len(df))
        print("Columns:", len(df.columns))
        print("Duplicate rows:", df.duplicated().sum())

        print("\nMissing values:")
        missing = df.isnull().sum()
        print(missing[missing > 0] if missing.sum() > 0 else "No missing values")

        sensors = {
            "Dissolved Oxygen": DO_KEYWORDS,
            "Temperature": TEMP_KEYWORDS,
            "pH": PH_KEYWORDS,
        }

        print("\nSensor statistics:")

        for sensor_name, keywords in sensors.items():
            column = find_column(df.columns, keywords)

            if column is None:
                print(f"{sensor_name}: Column not found")
                continue

            values = pd.to_numeric(df[column], errors="coerce").dropna()

            if values.empty:
                print(f"{sensor_name}: No numeric values")
                continue

            print(f"\n{sensor_name} ({column})")
            print("Valid values:", len(values))
            print("Minimum:", values.min())
            print("Maximum:", values.max())
            print("Mean:", round(values.mean(), 3))
            print("Median:", round(values.median(), 3))

    except Exception as error:
        print("ERROR:", error)


def main():
    files = sorted(
        list(DATASET_DIR.glob("*.csv")) +
        list(DATASET_DIR.glob("*.xlsx"))
    )

    print("Total dataset files:", len(files))

    for file_path in files:
        analyze_file(file_path)

    print("\nANALYSIS COMPLETED")


if __name__ == "__main__":
    main()
