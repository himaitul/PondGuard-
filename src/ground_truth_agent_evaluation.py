
from pathlib import Path
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "outputs"

DATASET = OUTPUT / "pondguard_multisensor_segment31.csv"
RESULTS = OUTPUT / "pondguard_multisensor_evaluation_results.csv"


def calculate_metrics(actual, predicted):
    actual = pd.Series(actual).astype(bool)
    predicted = pd.Series(predicted).astype(bool)

    tp = int((actual & predicted).sum())
    tn = int((~actual & ~predicted).sum())
    fp = int((~actual & predicted).sum())
    fn = int((actual & ~predicted).sum())

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    accuracy = (tp + tn) / len(actual) if len(actual) else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    return {
        "samples": len(actual),
        "TP": tp,
        "TN": tn,
        "FP": fp,
        "FN": fn,
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "specificity": round(specificity, 4),
        "f1_score": round(f1, 4),
    }


def main():
    print("=" * 65)
    print("PONDGUARD: GROUND TRUTH VS AGENT EVALUATION")
    print("=" * 65)

    if not DATASET.exists() or not RESULTS.exists():
        raise FileNotFoundError("Required evaluation CSV files are missing.")

    dataset = pd.read_csv(DATASET)
    results = pd.read_csv(RESULTS)

    if len(dataset) != len(results):
        raise ValueError("Dataset and result row counts do not match.")

    if results["row_number"].tolist() != list(range(1, len(results) + 1)):
        raise ValueError("Result row numbers are not sequential.")

    def normalize_time(series):
        return pd.to_datetime(
            series.astype(str).str.replace(" CET", "", regex=False),
            errors="coerce"
        )

    if not normalize_time(dataset["created_at"]).equals(
        normalize_time(results["timestamp"])
    ):
        raise ValueError("Dataset and Agent timestamps do not match.")

    # Only readings actually processed by the Agent are evaluated.
    valid = results["processing_status"].eq("PROCESSED")

    evaluation = pd.DataFrame({
        "timestamp": dataset["created_at"],
        "DO": pd.to_numeric(dataset["DO"], errors="coerce"),
        "DO_state": dataset["DO_state"].astype(str),
        "persistent_low_do": dataset["persistent_low_do"].astype(bool),
        "processing_status": results["processing_status"],
        "warning_state": results["warning_state"].fillna("NOT_EVALUATED"),
    })

    evaluation = evaluation.loc[valid].copy()

    # Two warning definitions:
    # Any warning = confirmed OR provisional.
    # Confirmed only = confirmed warning state.
    evaluation["any_warning"] = evaluation["warning_state"].isin([
        "CONFIRMED_WARNING",
        "PROVISIONAL_WARNING",
    ])

    evaluation["confirmed_warning"] = (
        evaluation["warning_state"] == "CONFIRMED_WARNING"
    )

    # Ground truth 1: instantaneous low-DO label.
    evaluation["ground_truth_low_do"] = (
        evaluation["DO_state"].str.lower() == "low"
    )

    # Ground truth 2: dataset's persistent low-DO label.
    evaluation["ground_truth_persistent_low_do"] = (
        evaluation["persistent_low_do"]
    )

    rows = []

    for label_name, truth_column in [
        ("Instantaneous DO_state Low", "ground_truth_low_do"),
        ("Persistent Low DO", "ground_truth_persistent_low_do"),
    ]:
        for prediction_name, prediction_column in [
            ("Confirmed + Provisional", "any_warning"),
            ("Confirmed Only", "confirmed_warning"),
        ]:
            metrics = calculate_metrics(
                evaluation[truth_column],
                evaluation[prediction_column],
            )
            metrics["ground_truth"] = label_name
            metrics["prediction"] = prediction_name
            rows.append(metrics)

    metrics_df = pd.DataFrame(rows)

    # Save row-level comparison and aggregate metrics separately.
    comparison_file = OUTPUT / "pondguard_ground_truth_comparison.csv"
    metrics_file = OUTPUT / "pondguard_ground_truth_metrics.csv"
    summary_file = OUTPUT / "pondguard_ground_truth_evaluation_summary.txt"

    evaluation.to_csv(comparison_file, index=False)
    metrics_df.to_csv(metrics_file, index=False)

    rejected = int((results["processing_status"] != "PROCESSED").sum())

    with open(summary_file, "w", encoding="utf-8") as file:
        file.write("PONDGUARD GROUND TRUTH VS AGENT EVALUATION\n")
        file.write("=" * 60 + "\n\n")
        file.write(f"Dataset rows: {len(dataset)}\n")
        file.write(f"Agent-processed rows: {len(evaluation)}\n")
        file.write(f"Rejected rows excluded: {rejected}\n\n")

        file.write("METRICS\n")
        file.write(metrics_df.to_string(index=False))
        file.write("\n\nMETHODOLOGY AND LIMITATIONS\n")
        file.write(
            "- Rejected readings are excluded from prediction metrics.\n"
            "- DO_state Low is an instantaneous dataset label.\n"
            "- persistent_low_do is evaluated as a separate dataset label.\n"
            "- Confirmed and provisional warnings are evaluated separately.\n"
            "- These are row-level comparisons, not event-level early-warning metrics.\n"
            "- Dataset labels are sensor-derived, not independent laboratory ground truth.\n"
            "- Results do not establish physical pond or aerator performance.\n"
        )

    print("\nEvaluation completed.")
    print(f"Dataset rows: {len(dataset)}")
    print(f"Agent-processed rows: {len(evaluation)}")
    print(f"Rejected rows excluded: {rejected}")

    print("\nMETRICS:")
    print(metrics_df.to_string(index=False))

    print("\nGenerated files:")
    print(comparison_file)
    print(metrics_file)
    print(summary_file)


if __name__ == "__main__":
    main()
