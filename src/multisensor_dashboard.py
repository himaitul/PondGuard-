from pathlib import Path
import os

import pandas as pd
import streamlit as st
import plotly.express as px


BASE_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = BASE_DIR / "outputs" / "pondguard_multisensor_segment31.csv"
RESULTS_PATH = BASE_DIR / "outputs" / "pondguard_multisensor_evaluation_results.csv"

SENSORS = ["DO", "Temperature", "Turbidity", "pH", "Ammonia", "Nitrate"]

# Matplotlib Set2-inspired color palette
SET2_PALETTE = [
    "#66C2A5",  # Mint Green
    "#FC8D62",  # Soft Orange
    "#8DA0CB",  # Lavender Blue
    "#E78AC3",  # Pink
    "#A6D854",  # Lime Green
    "#FFD92F",  # Warm Yellow
    "#E5C494",  # Beige
    "#B3B3B3",  # Soft Grey
]

SENSOR_COLORS = {
    sensor: SET2_PALETTE[index % len(SET2_PALETTE)]
    for index, sensor in enumerate(SENSORS)
}

CHART_TEMPLATE = "plotly_white"

st.set_page_config(
    page_title="PondGuard | Smart Pond Monitoring",
    page_icon="ðŸ",
    layout="wide",
)


def style_chart(fig, height=400):
    """Apply consistent PondGuard chart styling."""
    fig.update_layout(
        template=CHART_TEMPLATE,
        height=height,
        font=dict(
            family="Arial, sans-serif",
            size=13,
            color="#344054",
        ),
        title=dict(
            font=dict(size=19, color="#263238"),
            x=0.02,
        ),
        paper_bgcolor="white",
        plot_bgcolor="white",
        hoverlabel=dict(
            bgcolor="white",
            font_size=13,
        ),
        margin=dict(l=35, r=25, t=65, b=40),
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor="#E5E7EB",
        zeroline=False,
    )

    fig.update_yaxes(
        gridcolor="#EDF0F2",
        linecolor="#E5E7EB",
        zeroline=False,
    )

    return fig


def as_bool(series):
    if pd.api.types.is_bool_dtype(series):
        return series.fillna(False)

    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )


@st.cache_data
def load_data():
    dataset = pd.read_csv(DATASET_PATH)
    results = pd.read_csv(RESULTS_PATH)

    if len(dataset) != len(results):
        raise ValueError(
            f"Row mismatch: dataset={len(dataset)}, "
            f"evaluation={len(results)}"
        )

    required_results = [
        "row_number", "timestamp", "processing_status",
        "warning_state", "warning_triggered", "agent_action",
        "aerator_on", "decision_reason",
    ]

    for column in required_results:
        if column not in results.columns:
            raise ValueError(f"Missing evaluation column: {column}")

    for sensor in SENSORS:
        for suffix in ["_valid", "_status"]:
            column = sensor + suffix
            if column not in results.columns:
                raise ValueError(f"Missing evaluation column: {column}")

        if sensor not in dataset.columns:
            raise ValueError(f"Missing dataset sensor: {sensor}")

    if "timestamp" not in dataset.columns:
        raise ValueError("Dataset timestamp column is missing.")

    expected_rows = list(range(1, len(results) + 1))

    if results["row_number"].tolist() != expected_rows:
        raise ValueError("Evaluation row numbers are not sequential.")

    dataset_time = (
        dataset["timestamp"].astype("string")
        .str.replace(r"\s+CET$", "", regex=True).str.strip()
    )

    result_time = (
        results["timestamp"].astype("string")
        .str.replace(r"\s+CET$", "", regex=True).str.strip()
    )

    if not dataset_time.equals(result_time):
        raise ValueError("Dataset and evaluation timestamps do not match.")

    dataset = dataset.copy()
    results = results.copy()

    dataset["row_number"] = range(1, len(dataset) + 1)

    merged = dataset.merge(
        results,
        on="row_number",
        how="inner",
        suffixes=("_sensor", "_agent"),
        validate="one_to_one",
    )

    merged["display_time"] = pd.to_datetime(
        merged["timestamp_sensor"],
        errors="coerce",
    )

    return dataset, results, merged


if not DATASET_PATH.exists():
    st.error(f"Dataset not found: {DATASET_PATH}")
    st.stop()

if not RESULTS_PATH.exists():
    st.error(
        "Evaluation results not found. "
        "Run multisensor_evaluation_runner.py first."
    )
    st.stop()

try:
    dataset, results, data = load_data()
except Exception as error:
    st.error(f"Dashboard data validation failed: {error}")
    st.stop()


# SYSTEM OVERVIEW

st.title("ðŸ PondGuard")
st.subheader("Agentic AI-Based IoT Fish Pond Monitoring System")

st.caption(
    "Real-world sensor dataset | Autonomous DO safety decisions | "
    "Multi-sensor validation | Virtual aerator"
)

st.divider()
st.header("System Overview")

total = len(results)

processed = int(
    results["processing_status"].eq("PROCESSED").sum()
)

rejected = int(
    results["processing_status"]
    .eq("REJECTED_BY_EXISTING_AGENT").sum()
)

warnings = int(as_bool(results["warning_triggered"]).sum())

aerator_on = bool(as_bool(results["aerator_on"]).iloc[-1])
latest = results.iloc[-1]

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Readings", f"{total:,}")
c2.metric("Processed", f"{processed:,}")
c3.metric("Rejected", f"{rejected:,}")
c4.metric("Warnings Triggered", f"{warnings:,}")

c5, c6, c7 = st.columns(3)

c5.metric("Latest Agent Action", str(latest["agent_action"]))
c6.metric("Latest Warning State", str(latest["warning_state"]))
c7.metric("Virtual Aerator", "ON" if aerator_on else "OFF")

st.caption(
    "Aerator status represents the final state of the virtual Agent "
    "simulation, not a physical pond device."
)

st.divider()


# MULTI-SENSOR MONITORING

st.header("Multi-Sensor Monitoring")

selected_sensor = st.selectbox("Select sensor", SENSORS)

chart_data = data[
    ["row_number", "display_time", selected_sensor]
].copy()

chart_data[selected_sensor] = pd.to_numeric(
    chart_data[selected_sensor],
    errors="coerce",
)

chart_data[selected_sensor] = chart_data[selected_sensor].replace(
    [float("inf"), float("-inf")],
    float("nan"),
)

chart_data = chart_data.dropna(
    subset=["display_time", selected_sensor]
)

if chart_data.empty:
    st.warning(f"No valid numeric readings for {selected_sensor}.")
else:
    if len(chart_data) > 2000:
        step = max(1, len(chart_data) // 2000)
        chart_data = chart_data.iloc[::step].copy()

    fig = px.line(
        chart_data,
        x="display_time",
        y=selected_sensor,
        title=f"{selected_sensor} Sensor Readings",
        labels={
            "display_time": "Timestamp",
            selected_sensor: selected_sensor,
        },
    )

    fig.update_traces(
        line=dict(
            color=SENSOR_COLORS[selected_sensor],
            width=2.5,
        ),
        hovertemplate=(
            "Time: %{x}<br>"
            + selected_sensor
            + ": %{y:.4f}<extra></extra>"
        ),
    )

    fig = style_chart(fig, height=420)

    st.plotly_chart(fig, width="stretch")

st.caption(
    "Only finite numeric readings are plotted. Missing and infinite "
    "values are excluded from the chart."
)

st.divider()


# SENSOR DATA QUALITY

st.header("Sensor Data Quality")

quality_rows = []

for sensor in SENSORS:
    valid_flags = as_bool(results[f"{sensor}_valid"])

    statuses = (
        results[f"{sensor}_status"]
        .fillna("UNKNOWN")
        .astype(str)
        .str.strip()
        .str.upper()
    )

    valid_count = int(valid_flags.sum())
    missing_count = int(statuses.eq("MISSING").sum())
    nan_count = int(statuses.eq("NAN").sum())
    infinite_count = int(statuses.eq("INFINITE").sum())

    other_invalid = int(
        (
            (~valid_flags)
            & (~statuses.isin(["MISSING", "NAN", "INFINITE"]))
        ).sum()
    )

    quality_rows.append({
        "Sensor": sensor,
        "Valid": valid_count,
        "Missing": missing_count,
        "NaN": nan_count,
        "Infinite": infinite_count,
        "Other Invalid": other_invalid,
        "Invalid Total": total - valid_count,
        "Validity (%)": (
            round(valid_count / total * 100, 2)
            if total else 0
        ),
    })

quality_df = pd.DataFrame(quality_rows)

st.dataframe(
    quality_df,
    width="stretch",
    hide_index=True,
)

quality_chart = px.bar(
    quality_df,
    x="Sensor",
    y="Validity (%)",
    color="Sensor",
    color_discrete_map=SENSOR_COLORS,
    range_y=[0, 100],
    title="Sensor Validation Rate",
    text="Validity (%)",
)

quality_chart.update_traces(
    texttemplate="%{text:.2f}%",
    textposition="outside",
)

quality_chart = style_chart(quality_chart, height=420)

st.plotly_chart(quality_chart, width="stretch")

st.caption(
    "These are structural data-validation results. They do not establish "
    "the physical or scientific validity of sensor measurements."
)

st.divider()


# AGENT DECISION ANALYSIS

st.header("Agent Decision Analysis")

left, right = st.columns(2)

with left:
    action_counts = (
        results["agent_action"]
        .fillna("UNKNOWN")
        .value_counts()
        .rename_axis("Action")
        .reset_index(name="Count")
    )

    action_fig = px.bar(
        action_counts,
        x="Action",
        y="Count",
        color="Action",
        color_discrete_sequence=SET2_PALETTE,
        title="Autonomous Agent Actions",
        text="Count",
    )

    action_fig.update_traces(
        textposition="outside",
    )

    action_fig = style_chart(action_fig, height=420)

    st.plotly_chart(action_fig, width="stretch")

with right:
    warning_counts = (
        results["warning_state"]
        .fillna("NO_DECISION")
        .value_counts()
        .rename_axis("Warning State")
        .reset_index(name="Count")
    )

    warning_fig = px.pie(
        warning_counts,
        names="Warning State",
        values="Count",
        title="Warning State Distribution",
        color_discrete_sequence=SET2_PALETTE,
        hole=0.35,
    )

    warning_fig.update_traces(
        textposition="inside",
        textinfo="percent+label",
    )

    warning_fig = style_chart(warning_fig, height=420)

    st.plotly_chart(warning_fig, width="stretch")


# RECENT AGENT DECISIONS

st.header("Recent Agent Decisions")

recent_columns = [
    "row_number",
    "timestamp",
    "processing_status",
    "warning_state",
    "warning_triggered",
    "agent_action",
    "aerator_on",
    "decision_reason",
]

recent = results[recent_columns].tail(30).iloc[::-1]

st.dataframe(
    recent,
    width="stretch",
    hide_index=True,
)

st.divider()


# DATASET INFORMATION

st.header("Dataset Information")

i1, i2, i3 = st.columns(3)

i1.metric("Original Dataset Rows", f"{len(dataset):,}")
i2.metric("Sensor Parameters", len(SENSORS))
i3.metric("Evaluation Rows", f"{len(results):,}")

st.caption(
    "Source: PondGuard multi-sensor Segment 31 dataset. "
    "Ammonia is excluded from Agent decision inputs because its recorded "
    "values require further quality verification."
)

st.caption(
    "This dashboard visualizes recorded sensor data and software-based "
    "virtual control decisions. It does not claim physical aerator "
    "operation or measured pond recovery."
)

st.success(
    "PondGuard dashboard loaded successfully. "
    "Dataset and evaluation row alignment verified."
)



# LIVE MQTT SENSOR STREAM
# The fragment refreshes this section while the rest of the dashboard remains stable.
import json
from collections import deque

MQTT_EVENT_LOG = BASE_DIR / "outputs" / "mqtt_agent_events.jsonl"


def load_recent_mqtt_events(max_events=500):
    if not MQTT_EVENT_LOG.exists():
        return []

    recent_lines = deque(maxlen=max_events)
    with MQTT_EVENT_LOG.open("r", encoding="utf-8") as file:
        recent_lines.extend(file)

    events = []
    for line in recent_lines:
        try:
            event = json.loads(line)
            if isinstance(event, dict):
                events.append(event)
        except json.JSONDecodeError:
            continue

    return events


@st.fragment(run_every=5)
def render_live_mqtt_monitor():
    st.divider()
    st.header("Live MQTT Sensor Stream")
    st.caption(
        "Live messages received by the MQTT subscriber. "
        "This panel refreshes every 5 seconds while the dashboard is open."
    )

    events = load_recent_mqtt_events()

    if not events:
        st.info(
            "No MQTT messages received yet. Start the Mosquitto broker, "
            "MQTT subscriber, and CSV replay publisher."
        )
        return

    event_frame = pd.DataFrame(events)
    decisions = event_frame[
        event_frame.get("event_type", pd.Series(index=event_frame.index, dtype="object"))
        .eq("AGENT_DECISION")
    ].copy()

    latest = decisions.iloc[-1] if not decisions.empty else None

    metric_columns = st.columns(4)
    metric_columns[0].metric("MQTT Events", f"{len(events):,}")
    metric_columns[1].metric("Agent Readings", f"{len(decisions):,}")
    if not decisions.empty and "processing_latency_ms" in decisions.columns:
        average_latency = pd.to_numeric(
            decisions["processing_latency_ms"], errors="coerce"
        ).mean()
        metric_columns[2].metric(
            "Average Response Time",
            f"{average_latency:.2f} ms" if pd.notna(average_latency) else "N/A",
        )
    else:
        metric_columns[2].metric("Average Response Time", "N/A")

    if latest is not None:
        aerator_status = latest.get("aerator_on", False)
        metric_columns[3].metric(
            "Virtual Aerator",
            "ON" if str(aerator_status).strip().lower() in ("true", "1") else "OFF",
        )

        st.write("**Latest agent action:**", latest.get("agent_action", "Not available"))
        st.write("**Latest decision reason:**", latest.get("decision_reason", "Not available"))
        st.write("**Latest warning state:**", latest.get("warning_state", "Not available"))

    if not decisions.empty:
        display_columns = [
            column for column in [
                "received_at_utc",
                "source_timestamp",
                "do_value",
                "processing_status",
                "warning_state",
                "agent_action",
                "processing_latency_ms",
                "aerator_on",
                "valid_sensor_count",
                "invalid_sensor_count",
                "decision_reason",
            ]
            if column in decisions.columns
        ]
        st.subheader("Recent MQTT Agent Decisions")
        display_frame = (
            decisions[display_columns].tail(25).iloc[::-1]
            .rename(columns={"do_value": "DO (raw)"})
        )
        st.caption(
            "DO (raw) is the original reading from the replayed dataset."
        )
        st.dataframe(
            display_frame,
            width="stretch",
            hide_index=True,
        )

    errors = event_frame[
        event_frame.get("event_type", pd.Series(index=event_frame.index, dtype="object"))
        .eq("MESSAGE_ERROR")
    ]
    if not errors.empty:
        st.warning(f"MQTT processing errors recorded: {len(errors)}")


render_live_mqtt_monitor()

# ============================================================
# EVENT-LEVEL EARLY WARNING EVALUATION
# ============================================================

EVENT_RESULTS_PATH = BASE_DIR / "outputs" / "pondguard_event_level_results.csv"
EVENT_SUMMARY_PATH = BASE_DIR / "outputs" / "pondguard_event_level_summary.txt"
GROUND_TRUTH_METRICS_PATH = BASE_DIR / "outputs" / "pondguard_ground_truth_metrics.csv"
GROUND_TRUTH_COMPARISON_PATH = BASE_DIR / "outputs" / "pondguard_ground_truth_comparison.csv"


def render_event_level_evaluation():
    st.divider()
    st.header("Event-Level Early Warning Evaluation")
    st.caption(
        "Retrospective evaluation of warnings before persistent low-DO episodes. "
        "This is event coverage, not predictive accuracy."
    )

    if not EVENT_RESULTS_PATH.exists():
        st.warning(
            "Event-level results are not available. Run "
            "src/ground_truth_event_evaluation.py first."
        )
    else:
        events = pd.read_csv(EVENT_RESULTS_PATH)

        required = [
            "episode_id",
            "warning_detected",
            "confirmed_warning_detected",
            "provisional_warning_detected",
            "warning_lead_seconds",
        ]
        missing = [column for column in required if column not in events.columns]

        if missing:
            st.error(f"Event results are missing columns: {missing}")
        elif events.empty:
            st.info("The event-level evaluation file contains no episodes.")
        else:
            total_events = len(events)
            any_detected = as_bool(events["warning_detected"])
            confirmed_detected = as_bool(
                events["confirmed_warning_detected"]
            )
            provisional_detected = as_bool(
                events["provisional_warning_detected"]
            )

            any_count = int(any_detected.sum())
            confirmed_count = int(confirmed_detected.sum())
            provisional_count = int(provisional_detected.sum())

            lead_times = pd.to_numeric(
                events["warning_lead_seconds"], errors="coerce"
            ).dropna()

            st.subheader("Event Detection Coverage")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Low-DO Episodes", f"{total_events:,}")
            c2.metric(
                "Any Warning",
                f"{any_count / total_events * 100:.2f}%"
            )
            c3.metric(
                "Confirmed Warning",
                f"{confirmed_count / total_events * 100:.2f}%"
            )
            c4.metric(
                "Provisional Warning",
                f"{provisional_count / total_events * 100:.2f}%"
            )

            st.subheader("Warning Lead Time")
            l1, l2, l3 = st.columns(3)
            l1.metric(
                "Mean Lead Time",
                f"{lead_times.mean():.1f} sec" if not lead_times.empty else "N/A"
            )
            l2.metric(
                "Median Lead Time",
                f"{lead_times.median():.1f} sec" if not lead_times.empty else "N/A"
            )
            l3.metric(
                "Episodes Without Warning",
                f"{total_events - any_count:,}"
            )

            coverage = pd.DataFrame({
                "Warning Category": [
                    "Any Warning",
                    "Confirmed Warning",
                    "Provisional Warning",
                ],
                "Detected Episodes": [
                    any_count,
                    confirmed_count,
                    provisional_count,
                ],
            })
            coverage["Detection Coverage (%)"] = (
                coverage["Detected Episodes"] / total_events * 100
            ).round(2)

            st.dataframe(
                coverage,
                use_container_width=True,
                hide_index=True,
            )

            if not lead_times.empty:
                lead_frame = pd.DataFrame({
                    "Lead Time (seconds)": lead_times
                })
                lead_fig = px.histogram(
                    lead_frame,
                    x="Lead Time (seconds)",
                    nbins=15,
                    title="Distribution of Warning Lead Time",
                )
                st.plotly_chart(
                    style_chart(lead_fig, height=360),
                    use_container_width=True,
                )

            st.subheader("Individual Low-DO Episodes")
            display_columns = [
                "episode_id",
                "start_time",
                "end_time",
                "reading_count",
                "minimum_do",
                "warning_detected",
                "confirmed_warning_detected",
                "provisional_warning_detected",
                "first_warning_time",
                "warning_lead_seconds",
            ]
            available = [
                column for column in display_columns
                if column in events.columns
            ]
            st.dataframe(
                events[available],
                use_container_width=True,
                hide_index=True,
            )

    st.info(
        "Method: DO below 2.0 for at least five consecutive readings, "
        "with gaps no greater than 60 seconds. Warnings are counted only "
        "in the 120 seconds before episode onset. Results are retrospective "
        "and do not establish predictive accuracy or physical hardware performance."
    )


# ============================================================
# ROW-LEVEL GROUND-TRUTH METRICS
# ============================================================

def render_ground_truth_metrics():
    st.divider()
    st.header("Ground Truth vs Agent Metrics")
    st.caption(
        "Row-level comparison of dataset-derived labels against Agent warnings. "
        "Rejected readings were excluded from these metrics."
    )

    if not GROUND_TRUTH_METRICS_PATH.exists():
        st.warning(
            "Ground-truth metrics are not available. Run "
            "src/ground_truth_agent_evaluation.py first."
        )
        return

    metrics = pd.read_csv(GROUND_TRUTH_METRICS_PATH)

    required = [
        "ground_truth",
        "prediction",
        "samples",
        "TP",
        "TN",
        "FP",
        "FN",
        "accuracy",
        "precision",
        "recall",
        "specificity",
        "f1_score",
    ]
    missing = [column for column in required if column not in metrics.columns]

    if missing:
        st.error(f"Metrics file is missing columns: {missing}")
        return

    st.dataframe(
        metrics,
        use_container_width=True,
        hide_index=True,
    )

    st.warning(
        "Important: DO_state and persistent_low_do are dataset-derived labels, "
        "not independent laboratory ground truth. Row-level warning comparisons "
        "may count valid early warnings as false positives when they occur "
        "before an event. Interpret these metrics together with event-level coverage."
    )

    if GROUND_TRUTH_COMPARISON_PATH.exists():
        with st.expander("View row-level prediction comparison"):
            comparison = pd.read_csv(GROUND_TRUTH_COMPARISON_PATH)
            st.write(f"Compared Agent-processed readings: {len(comparison):,}")
            st.dataframe(
                comparison.tail(200).iloc[::-1],
                use_container_width=True,
                hide_index=True,
            )


from report_export import render_report_exports

render_report_exports(BASE_DIR, dataset, results)

# ============================================================
# OPTIONAL GEMINI LLM DECISION EXPLANATION
# ============================================================

st.divider()
st.header("Gemini Decision Explanation")
st.caption(
    "Optional LLM-generated explanation of the existing Agent decision. "
    "Gemini has no authority to change warning states or control the virtual aerator."
)

with st.expander("Explain the latest evaluated pond condition with Gemini"):
    gemini_api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not gemini_api_key:
        st.info(
            "Gemini is not configured. Set GEMINI_API_KEY in PowerShell "
            "and restart the dashboard to enable this optional feature."
        )
    else:
        st.caption(
            "The current historical evaluation row is sent to Gemini only "
            "when you click the button. No automatic request is made."
        )
        if st.button("Generate Gemini explanation", key="pondguard_gemini_explain"):
            try:
                from gemini_explainer import explain_pondguard_decision

                latest_sensor = dataset.iloc[-1]
                latest_result = results.iloc[-1]
                context = {
                    "timestamp": str(latest_result.get("timestamp", "Unknown")),
                    "dissolved_oxygen": latest_sensor.get("DO"),
                    "temperature": latest_sensor.get("Temperature"),
                    "turbidity": latest_sensor.get("Turbidity"),
                    "ph": latest_sensor.get("pH"),
                    "nitrate": latest_sensor.get("Nitrate"),
                    "warning_state": str(latest_result.get("warning_state", "Unknown")),
                    "warning_triggered": str(latest_result.get("warning_triggered", "Unknown")),
                    "agent_action": str(latest_result.get("agent_action", "Unknown")),
                    "decision_reason": str(latest_result.get("decision_reason", "Unknown")),
                    "virtual_aerator_on": str(latest_result.get("aerator_on", "Unknown")),
                    "processing_status": str(latest_result.get("processing_status", "Unknown")),
                    "ammonia_control_policy": "Ammonia is excluded from Agent control decisions.",
                    "hardware_status": "Software-only virtual aerator; no physical hardware is connected.",
                }
                with st.spinner("Gemini is preparing an explanation..."):
                    explanation = explain_pondguard_decision(
                        api_key=gemini_api_key,
                        context=context,
                        model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
                    )
                st.session_state["pondguard_gemini_explanation"] = explanation
            except Exception as error:
                st.error(
                    "Gemini explanation failed. The original Agent decision "
                    f"remains unchanged. Details: {error}"
                )

        if st.session_state.get("pondguard_gemini_explanation"):
            st.markdown(st.session_state["pondguard_gemini_explanation"])
            st.caption(
                "AI-generated explanation only. Verify operational recommendations; "
                "the deterministic PondGuard Agent remains authoritative."
            )
