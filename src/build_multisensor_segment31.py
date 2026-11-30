from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent

DATASET_FILE = ROOT / "datasets" / "IoTpond3.csv"
QUALITY_FILE = ROOT / "outputs" / "sensor_quality_flags.csv"

OUTPUT_FILE = (
    ROOT / "outputs" /
    "pondguard_multisensor_segment31.csv"
)

EXPECTED_ROWS = 38299

print("\n" + "=" * 65)
print("PONDGUARD MULTI-SENSOR DATASET BUILDER")
print("=" * 65)


# --------------------------------------------------
# 1. Load original dataset
# --------------------------------------------------

raw = pd.read_csv(
    DATASET_FILE,
    low_memory=False
)


# --------------------------------------------------
# 2. Normalize timestamps
# --------------------------------------------------

raw["timestamp"] = pd.to_datetime(
    raw["created_at"].astype("string").str.strip()
    .str.replace(r"\s+CET$", "", regex=True),
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

raw = raw.dropna(
    subset=["timestamp"]
)

raw = raw.sort_values(
    "timestamp"
).reset_index(drop=True)


# --------------------------------------------------
# 3. Reconstruct Segment 31
# --------------------------------------------------

raw["gap_seconds"] = (
    raw["timestamp"].diff().dt.total_seconds()
)

raw["segment"] = (
    raw["gap_seconds"] > 300
).cumsum()

segment = (
    raw[raw["segment"] == 31]
    .copy()
    .reset_index(drop=True)
)

if segment.empty:
    raise RuntimeError(
        "Segment 31 was not found."
    )

if len(segment) != EXPECTED_ROWS:
    raise RuntimeError(
        f"Unexpected Segment 31 row count: {len(segment)}"
    )


# --------------------------------------------------
# 4. Map sensor columns
# --------------------------------------------------

column_map = {
    "Dissolved Oxygen(g/ml)": "DO",
    "Temperature(C)": "Temperature",
    "Turbidity(NTU)": "Turbidity",
    "PH": "pH",
    "Ammonia(g/ml)": "Ammonia",
    "Nitrate(g/ml)": "Nitrate"
}

missing_columns = [
    column
    for column in column_map
    if column not in segment.columns
]

if missing_columns:
    raise RuntimeError(
        f"Missing original sensor columns: {missing_columns}"
    )


# --------------------------------------------------
# 5. Build multi-sensor dataset
# --------------------------------------------------

result = pd.DataFrame({
    "timestamp": segment["timestamp"],
    "created_at": segment["created_at"],
    "entry_id": segment["entry_id"]
})

for original, normalized in column_map.items():

    result[normalized] = pd.to_numeric(
        segment[original],
        errors="coerce"
    )


# --------------------------------------------------
# 6. Load existing DO quality flags
# --------------------------------------------------

quality = pd.read_csv(
    QUALITY_FILE
)

quality["timestamp"] = pd.to_datetime(
    quality["created_at"],
    format="%Y-%m-%d %H:%M:%S",
    errors="coerce"
)

quality = quality.dropna(
    subset=["timestamp"]
)

quality_segment = quality[
    quality["timestamp"].isin(result["timestamp"])
].copy()

quality_segment = quality_segment.sort_values(
    "timestamp"
).reset_index(drop=True)


# --------------------------------------------------
# 7. Verify timestamp alignment
# --------------------------------------------------

if len(quality_segment) != len(result):
    raise RuntimeError(
        "Quality flag row count does not match Segment 31."
    )

if not quality_segment["timestamp"].reset_index(
    drop=True
).equals(result["timestamp"].reset_index(drop=True)):

    raise RuntimeError(
        "Timestamp alignment failed."
    )


# --------------------------------------------------
# 8. Verify existing sensor values
# --------------------------------------------------

for column in ["DO", "Temperature", "pH"]:

    original_values = result[column].to_numpy(
        dtype=float
    )

    quality_values = pd.to_numeric(
        quality_segment[column],
        errors="coerce"
    ).to_numpy(dtype=float)

    if not np.allclose(
        original_values,
        quality_values,
        equal_nan=True
    ):
        raise RuntimeError(
            f"Existing {column} values do not match."
        )


# --------------------------------------------------
# 9. Attach existing DO quality history
# --------------------------------------------------

flag_columns = [
    "previous_DO",
    "next_DO",
    "previous_gap",
    "next_gap",
    "DO_state",
    "rapid_change",
    "suspected_spike",
    "persistent_low_do",
    "quality_flag"
]

for column in flag_columns:

    if column not in quality_segment.columns:
        raise RuntimeError(
            f"Missing quality flag column: {column}"
        )

    result[column] = (
        quality_segment[column].to_numpy()
    )


# --------------------------------------------------
# 10. Structural quality flags for every sensor
# --------------------------------------------------

for column in column_map.values():

    values = result[column]

    numeric_values = values.to_numpy(
        dtype=float
    )

    result[f"{column}_finite"] = np.isfinite(
        numeric_values
    )

    result[f"{column}_missing"] = values.isna()

    result[f"{column}_infinite"] = np.isinf(
        numeric_values
    )


# --------------------------------------------------
# 11. Final dataset validation
# --------------------------------------------------

print("\nDATASET VALIDATION")

print("Rows:", len(result))
print("Expected rows:", EXPECTED_ROWS)

print("Timestamp match: PASS")
print("DO match: PASS")
print("Temperature match: PASS")
print("pH match: PASS")


# --------------------------------------------------
# 12. Sensor quality summary
# --------------------------------------------------

print("\nSENSOR QUALITY SUMMARY")

for column in column_map.values():

    values = result[column]

    finite_values = values[
        np.isfinite(values.to_numpy(dtype=float))
    ]

    finite_count = int(
        result[f"{column}_finite"].sum()
    )

    missing_count = int(
        result[f"{column}_missing"].sum()
    )

    infinite_count = int(
        result[f"{column}_infinite"].sum()
    )

    if len(finite_values) > 0:
        minimum = finite_values.min()
        maximum = finite_values.max()
    else:
        minimum = None
        maximum = None

    print(
        f"{column}: "
        f"finite={finite_count}, "
        f"missing={missing_count}, "
        f"infinite={infinite_count}, "
        f"min_finite={minimum}, "
        f"max_finite={maximum}"
    )


# --------------------------------------------------
# 13. Structural consistency checks
# --------------------------------------------------

for column in column_map.values():

    finite = result[f"{column}_finite"]
    missing = result[f"{column}_missing"]
    infinite = result[f"{column}_infinite"]

    if not (finite | missing | infinite).all():
        raise RuntimeError(
            f"Unclassified sensor values found: {column}"
        )

    if (finite & missing).any():
        raise RuntimeError(
            f"Finite and missing flags overlap: {column}"
        )

    if (finite & infinite).any():
        raise RuntimeError(
            f"Finite and infinite flags overlap: {column}"
        )

    if (missing & infinite).any():
        raise RuntimeError(
            f"Missing and infinite flags overlap: {column}"
        )

    if int(finite.sum() + missing.sum() + infinite.sum()) != len(result):
        raise RuntimeError(
            f"Sensor classification count mismatch: {column}"
        )


# --------------------------------------------------
# 14. Save separate output file
# --------------------------------------------------

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True
)

result.to_csv(
    OUTPUT_FILE,
    index=False
)


# --------------------------------------------------
# 15. Verify saved output
# --------------------------------------------------

saved = pd.read_csv(
    OUTPUT_FILE,
    low_memory=False
)

if len(saved) != EXPECTED_ROWS:
    raise RuntimeError(
        "Saved dataset row count verification failed."
    )

for column in column_map.values():

    expected_finite = int(
        result[f"{column}_finite"].sum()
    )

    actual_finite = int(
        saved[f"{column}_finite"].sum()
    )

    if expected_finite != actual_finite:
        raise RuntimeError(
            f"Saved finite flag verification failed: {column}"
        )


# --------------------------------------------------
# 16. Final report
# --------------------------------------------------

print("\nOUTPUT FILE")
print(OUTPUT_FILE)

print("Saved rows:", len(saved))
print("Saved columns:", len(saved.columns))

print("\nPASS: Multi-sensor dataset rebuilt successfully.")

print(
    "All six sensors have finite, missing, "
    "and infinite indicators."
)

print(
    "Original sensor values were preserved. "
    "No missing or infinite values were silently replaced."
)

print(
    "Original project datasets and existing "
    "evaluation files were not modified."
)
