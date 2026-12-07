
from io import BytesIO
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


def count_rejected_readings(dataset, results):
    """
    Count rejected readings accurately.

    Priority:
    1. Count rejected statuses in results.
    2. Count rejected statuses in the original dataset.
    3. If rejected rows were removed before results were created,
       calculate dataset size minus processed results size.
    """

    status_columns = [
        "processing_status",
        "Processing_Status",
        "status",
        "Status",
    ]

    for frame in (results, dataset):
        if frame is None or frame.empty:
            continue

        status_column = next(
            (column for column in status_columns if column in frame.columns),
            None,
        )

        if status_column is not None:
            statuses = (
                frame[status_column]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.upper()
            )

            rejected_count = statuses.str.startswith("REJECTED").sum()

            if rejected_count > 0:
                return int(rejected_count)

    dataset_count = len(dataset) if dataset is not None else 0
    processed_count = len(results) if results is not None else 0

    return max(0, dataset_count - processed_count)


def create_pdf_report(base_dir, dataset, results):
    output = BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )

    styles = getSampleStyleSheet()
    story = []

    dataset_count = len(dataset) if dataset is not None else 0
    processed_count = len(results) if results is not None else 0
    rejected_count = count_rejected_readings(dataset, results)

    story.append(
        Paragraph(
            "PondGuard Evaluation Report",
            styles["Title"],
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        Paragraph(
            "Agentic AI-Based IoT Fish Pond Monitoring System",
            styles["Heading2"],
        )
    )

    story.append(
        Paragraph(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            styles["Normal"],
        )
    )

    story.append(Spacer(1, 18))

    summary = [
        ["Evaluation Metric", "Value"],
        ["Dataset Readings", f"{dataset_count:,}"],
        ["Processed Readings", f"{processed_count:,}"],
        ["Rejected Readings", f"{rejected_count:,}"],
    ]

    summary_table = Table(
        summary,
        colWidths=[250, 180],
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7),
        ])
    )

    story.append(summary_table)
    story.append(Spacer(1, 20))

    report_files = [
        ("Multisensor Evaluation Results",
         "pondguard_multisensor_evaluation_results.csv"),

        ("Event-Level Evaluation",
         "pondguard_event_level_results.csv"),

        ("Ground-Truth Metrics",
         "pondguard_ground_truth_metrics.csv"),

        ("Ground-Truth Comparison",
         "pondguard_ground_truth_comparison.csv"),
    ]

    output_dir = Path(base_dir) / "outputs"

    for title, filename in report_files:
        path = output_dir / filename

        story.append(
            Paragraph(title, styles["Heading2"])
        )

        if not path.exists():
            story.append(
                Paragraph(
                    f"Report unavailable: {filename}",
                    styles["Normal"],
                )
            )
            story.append(Spacer(1, 12))
            continue

        try:
            frame = pd.read_csv(path)

            if frame.empty:
                story.append(
                    Paragraph(
                        "No evaluation records available.",
                        styles["Normal"],
                    )
                )
                story.append(Spacer(1, 12))
                continue

            preview = frame.head(15).fillna("").astype(str)

            table_data = [
                [str(column)[:25] for column in preview.columns]
            ]

            for _, row in preview.iterrows():
                table_data.append([
                    str(value)[:35]
                    for value in row.tolist()
                ])

            report_table = Table(
                table_data,
                repeatRows=1,
            )

            report_table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ])
            )

            story.append(report_table)
            story.append(Spacer(1, 15))

        except Exception as error:
            story.append(
                Paragraph(
                    f"Could not read {filename}: {str(error)}",
                    styles["Normal"],
                )
            )
            story.append(Spacer(1, 12))

    story.append(Spacer(1, 10))

    story.append(
        Paragraph(
            "Note: PondGuard uses historical real-world dataset replay. "
            "The aerator represents a software simulation, not physical hardware.",
            styles["Italic"],
        )
    )

    document.build(story)

    output.seek(0)
    return output.getvalue()


def render_report_exports(base_dir, dataset, results):
    st.divider()
    st.header("Evaluation Report Downloads")

    st.caption(
        "Download PondGuard evaluation datasets and the combined PDF report."
    )

    output_dir = Path(base_dir) / "outputs"

    files = [
        "pondguard_multisensor_evaluation_results.csv",
        "pondguard_event_level_results.csv",
        "pondguard_ground_truth_metrics.csv",
        "pondguard_ground_truth_comparison.csv",
    ]

    columns = st.columns(2)

    for index, filename in enumerate(files):
        path = output_dir / filename

        if path.exists():
            with path.open("rb") as file:
                content = file.read()

            columns[index % 2].download_button(
                label=f"Download {filename}",
                data=content,
                file_name=filename,
                mime="text/csv",
                key=f"download_{filename}",
                use_container_width=True,
            )
        else:
            columns[index % 2].warning(
                f"Missing: {filename}"
            )

    pdf_data = create_pdf_report(
        base_dir,
        dataset,
        results,
    )

    st.download_button(
        label="Download Complete Evaluation Report (PDF)",
        data=pdf_data,
        file_name="PondGuard_Evaluation_Report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
