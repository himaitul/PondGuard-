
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
    PageBreak,
)


def count_rejected_readings(results):
    """Count every Agent rejection status, including named rejection variants."""
    if "processing_status" not in results.columns:
        return 0
    statuses = results["processing_status"].fillna("").astype(str).str.strip().str.upper()
    return int(statuses.str.startswith("REJECTED").sum())


def count_processed_readings(results):
    """Count readings accepted for Agent evaluation."""
    if "processing_status" not in results.columns:
        return len(results)
    return int(results["processing_status"].astype(str).str.upper().eq("PROCESSED").sum())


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

    story.append(Paragraph(
        "PondGuard Evaluation Report",
        styles["Title"]
    ))

    story.append(Spacer(1, 12))

    story.append(Paragraph(
        "Agentic AI-Based IoT Fish Pond Monitoring System",
        styles["Heading2"]
    ))

    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        styles["Normal"]
    ))

    story.append(Spacer(1, 18))

    summary = [
        ["Evaluation Metric", "Value"],
        ["Dataset Readings", f"{len(dataset):,}"],
        ["Processed Readings", f"{count_processed_readings(results):,}"],
        [
            "Rejected Readings",
            str(count_rejected_readings(results))
        ],
    ]

    table = Table(summary, colWidths=[250, 180])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))

    story.append(table)
    story.append(Spacer(1, 20))

    report_files = [
        ("Event-Level Evaluation", "pondguard_event_level_results.csv"),
        ("Ground-Truth Metrics", "pondguard_ground_truth_metrics.csv"),
        ("Ground-Truth Comparison", "pondguard_ground_truth_comparison.csv"),
    ]

    for title, filename in report_files:
        path = Path(base_dir) / "outputs" / filename

        story.append(Paragraph(title, styles["Heading2"]))

        if not path.exists():
            story.append(Paragraph(
                f"Report unavailable: {filename}",
                styles["Normal"]
            ))
            story.append(Spacer(1, 12))
            continue

        frame = pd.read_csv(path)

        if frame.empty:
            story.append(Paragraph(
                "No evaluation records available.",
                styles["Normal"]
            ))
            continue

        preview = frame.head(15).fillna("").astype(str)

        table_data = [
            [str(column)[:25] for column in preview.columns]
        ]

        for _, row in preview.iterrows():
            table_data.append([
                str(value)[:35] for value in row.tolist()
            ])

        report_table = Table(
            table_data,
            repeatRows=1
        )

        report_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))

        story.append(report_table)
        story.append(Spacer(1, 15))

    story.append(Paragraph(
        "Note: PondGuard uses historical real-world dataset replay. "
        "The aerator represents a software simulation, not physical hardware.",
        styles["Italic"]
    ))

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

    pdf_data = create_pdf_report(
        base_dir,
        dataset,
        results
    )

    st.download_button(
        label="Download Complete Evaluation Report (PDF)",
        data=pdf_data,
        file_name="PondGuard_Evaluation_Report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
