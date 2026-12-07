
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "outputs"

DATASET = OUTPUT / "pondguard_multisensor_segment31.csv"
RESULTS = OUTPUT / "pondguard_multisensor_evaluation_results.csv"

DO_THRESHOLD = 2.0
MIN_READINGS = 5
MAX_GAP_SECONDS = 60
WARNING_WINDOW_SECONDS = 120


def main():
    print("=" * 65)
    print("PONDGUARD EVENT-LEVEL EARLY WARNING EVALUATION")
    print("=" * 65)

    dataset = pd.read_csv(DATASET)
    results = pd.read_csv(RESULTS)

    dataset["time"] = pd.to_datetime(
        dataset["created_at"].astype(str).str.replace(
            " CET", "", regex=False
        )
    )
    results["time"] = pd.to_datetime(
        results["timestamp"].astype(str).str.replace(
            " CET", "", regex=False
        )
    )

    if len(dataset) != len(results):
        raise ValueError("Dataset and results are not aligned.")

    if not dataset["time"].equals(results["time"]):
        raise ValueError("Timestamp mismatch.")

    df = pd.DataFrame({
        "time": dataset["time"],
        "DO": pd.to_numeric(dataset["DO"], errors="coerce"),
        "processing_status": results["processing_status"],
        "warning_state": results["warning_state"].fillna("NOT_EVALUATED"),
    })

    # Build persistent low-DO episodes.
    df["low_do"] = df["DO"] < DO_THRESHOLD
    df["gap"] = df["time"].diff().dt.total_seconds()

    episode_groups = []
    current = []

    for idx, row in df.iterrows():
        if not row["low_do"] or pd.isna(row["DO"]):
            if current:
                episode_groups.append(current)
                current = []
            continue

        if current and row["gap"] > MAX_GAP_SECONDS:
            episode_groups.append(current)
            current = []

        current.append(idx)

    if current:
        episode_groups.append(current)

    episodes = []

    for group in episode_groups:
        if len(group) < MIN_READINGS:
            continue

        part = df.loc[group]
        start = part["time"].iloc[0]
        end = part["time"].iloc[-1]

        episodes.append({
            "episode_id": len(episodes) + 1,
            "start_time": start,
            "end_time": end,
            "reading_count": len(part),
            "minimum_do": part["DO"].min(),
            "duration_seconds": (
                end - start
            ).total_seconds(),
        })

    episode_results = []

    confirmed_detected = 0
    provisional_detected = 0
    any_detected = 0

    for episode in episodes:
        start = episode["start_time"]
        window_start = start - pd.Timedelta(
            seconds=WARNING_WINDOW_SECONDS
        )

        # Strict early-warning window: before event onset.
        window = df[
            (df["time"] >= window_start)
            & (df["time"] < start)
            & (df["processing_status"] == "PROCESSED")
        ]

        confirmed = window[
            window["warning_state"] == "CONFIRMED_WARNING"
        ]

        provisional = window[
            window["warning_state"] == "PROVISIONAL_WARNING"
        ]

        all_warnings = window[
            window["warning_state"].isin([
                "CONFIRMED_WARNING",
                "PROVISIONAL_WARNING",
            ])
        ]

        detected = not all_warnings.empty
        confirmed_found = not confirmed.empty
        provisional_found = not provisional.empty

        first_warning = (
            all_warnings["time"].min()
            if detected else pd.NaT
        )

        lead_time = (
            (start - first_warning).total_seconds()
            if detected else None
        )

        any_detected += int(detected)
        confirmed_detected += int(confirmed_found)
        provisional_detected += int(provisional_found)

        episode_results.append({
            **episode,
            "warning_window_start": window_start,
            "warning_readings": len(all_warnings),
            "confirmed_warning_readings": len(confirmed),
            "provisional_warning_readings": len(provisional),
            "warning_detected": detected,
            "confirmed_warning_detected": confirmed_found,
            "provisional_warning_detected": provisional_found,
            "first_warning_time": first_warning,
            "warning_lead_seconds": lead_time,
        })

    total = len(episodes)

    def percentage(count):
        return round(count / total * 100, 2) if total else 0.0

    episode_df = pd.DataFrame(episode_results)

    episode_file = OUTPUT / "pondguard_event_level_results.csv"
    summary_file = OUTPUT / "pondguard_event_level_summary.txt"

    episode_df.to_csv(episode_file, index=False)

    lead_times = episode_df[
        "warning_lead_seconds"
    ].dropna() if total else pd.Series(dtype=float)

    summary = [
        "PONDGUARD EVENT-LEVEL EARLY WARNING EVALUATION",
        "=" * 60,
        f"Dataset readings: {len(df)}",
        f"Low-DO episodes: {total}",
        f"DO threshold: below {DO_THRESHOLD}",
        f"Minimum consecutive readings: {MIN_READINGS}",
        f"Maximum gap: {MAX_GAP_SECONDS} seconds",
        f"Pre-event warning window: {WARNING_WINDOW_SECONDS} seconds",
        "",
        f"Any warning detected: {any_detected} ({percentage(any_detected)}%)",
        f"Confirmed warning detected: {confirmed_detected} ({percentage(confirmed_detected)}%)",
        f"Provisional warning detected: {provisional_detected} ({percentage(provisional_detected)}%)",
        "",
        f"Mean warning lead time: {lead_times.mean() if len(lead_times) else 'N/A'} seconds",
        f"Median warning lead time: {lead_times.median() if len(lead_times) else 'N/A'} seconds",
        "",
        "METHODOLOGY",
        "- Episodes require consecutive DO readings below 2.0.",
        "- At least five readings are required.",
        "- Consecutive readings must be no more than 60 seconds apart.",
        "- Only warnings before episode onset are counted.",
        "- Warning window is 120 seconds before episode onset.",
        "- This is event-level retrospective evaluation.",
        "- It does not establish predictive accuracy or physical hardware performance.",
    ]

    summary_text = "\n".join(summary)
    summary_file.write_text(summary_text, encoding="utf-8")

    print(summary_text)
    print("\nGenerated:")
    print(episode_file)
    print(summary_file)


if __name__ == "__main__":
    main()
