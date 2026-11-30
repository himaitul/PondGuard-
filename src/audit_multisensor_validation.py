from pathlib import Path

import pandas as pd

from multi_sensor_validator import (
    SENSOR_FIELDS,
    validate_multi_sensor_reading
)


ROOT = Path(__file__).resolve().parent.parent

DATASET_FILE = (
    ROOT / "outputs" /
    "pondguard_multisensor_segment31.csv"
)


def main():

    print("\n" + "=" * 65)
    print("PONDGUARD MULTI-SENSOR VALIDATION AUDIT")
    print("=" * 65)

    data = pd.read_csv(
        DATASET_FILE,
        low_memory=False
    )

    summary = {
        sensor: {
            "VALID": 0,
            "MISSING": 0,
            "NAN": 0,
            "INFINITE": 0,
            "BOOLEAN": 0,
            "NON_NUMERIC": 0,
            "UNKNOWN_SENSOR": 0
        }
        for sensor in SENSOR_FIELDS
    }

    total_rows = len(data)

    for _, row in data.iterrows():

        reading = {
            sensor: row[sensor]
            for sensor in SENSOR_FIELDS
        }

        result = validate_multi_sensor_reading(
            reading
        )

        for sensor, validation in result.sensor_results.items():

            summary[sensor][validation.status] += 1

    print("\nDATASET SUMMARY")
    print("Total rows:", total_rows)

    print("\nSENSOR VALIDATION SUMMARY")

    report = pd.DataFrame(summary).T

    print(report.to_string())

    print("\nVALIDATION TOTALS")

    for sensor in SENSOR_FIELDS:

        total = sum(summary[sensor].values())

        print(
            f"{sensor}: "
            f"{total}/{total_rows} classified"
        )

        if total != total_rows:
            raise RuntimeError(
                f"Classification mismatch: {sensor}"
            )

    print("\nFINAL RESULT")
    print("PASS: Every sensor reading was classified.")
    print("Original dataset was not modified.")
    print("Agent state and evaluation files were not modified.")


if __name__ == "__main__":
    main()
