
"""
PondGuard Integrated Monitoring Dashboard

Includes:
1. Historical sensor monitoring
2. Historical Agent evaluation
3. Current Agent activity logs
4. Baseline comparison
5. Isolated end-to-end Agent demonstration

The demonstration uses temporary storage and simulated inputs.
It does not modify production Agent logs or state.
"""

from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO

import pandas as pd
import plotly.express as px
import streamlit as st

from evaluation_agent_adapter import EvaluationAgentAdapter
from warning_policy import SensorReading


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "outputs"

SENSOR_FILE = OUTPUT_DIR / "pondguard_evaluation_segment31.csv"
EVALUATION_FILE = OUTPUT_DIR / "pondguard_evaluation_results.csv"
DECISION_FILE = OUTPUT_DIR / "agent_decision_log.csv"
MEMORY_FILE = OUTPUT_DIR / "agent_memory_log.csv"
COMPARISON_FILE = OUTPUT_DIR / "baseline_vs_pondguard_comparison.csv"


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="PondGuard | Monitoring Dashboard",
    page_icon="🐟",
    layout="wide"
)


# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data(ttl=10)
def load_csv(path_string):

    path = Path(path_string)

    if not path.exists():
        return None

    try:
        return pd.read_csv(path)
    except Exception:
        return None


sensor_df = load_csv(str(SENSOR_FILE))
evaluation_df = load_csv(str(EVALUATION_FILE))
decision_df = load_csv(str(DECISION_FILE))
memory_df = load_csv(str(MEMORY_FILE))
comparison_df = load_csv(str(COMPARISON_FILE))


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("🐟 PondGuard")
st.subheader("Intelligent Fish Pond Monitoring System")

st.caption(
    "Historical sensor evaluation, autonomous Agent monitoring "
    "and isolated demonstration"
)


# --------------------------------------------------
# VALIDATE DATA SOURCES
# --------------------------------------------------

required_files = {
    "Historical sensor dataset": sensor_df,
    "Evaluation results": evaluation_df,
    "Agent decision log": decision_df,
    "Agent memory log": memory_df,
    "Baseline comparison": comparison_df
}

missing_files = [
    name for name, dataframe in required_files.items()
    if dataframe is None
]

if missing_files:

    st.error("Some required data files are missing or unreadable.")

    for name in missing_files:
        st.write(f"- {name}")

    st.stop()


required_sensor_columns = [
    "created_at", "DO", "Temperature", "pH"
]

required_evaluation_columns = [
    "created_at",
    "current_do",
    "processing_status",
    "warning_state",
    "warning_triggered",
    "agent_action",
    "aerator_on"
]

if not all(column in sensor_df.columns for column in required_sensor_columns):
    st.error("Unexpected historical sensor dataset structure.")
    st.stop()

if not all(
    column in evaluation_df.columns
    for column in required_evaluation_columns
):
    st.error("Unexpected evaluation results structure.")
    st.stop()


# --------------------------------------------------
# DATA PREPARATION
# --------------------------------------------------

sensor_df = sensor_df.copy()
evaluation_df = evaluation_df.copy()
decision_df = decision_df.copy()
memory_df = memory_df.copy()
comparison_df = comparison_df.copy()

sensor_df["created_at"] = pd.to_datetime(
    sensor_df["created_at"], errors="coerce"
)

evaluation_df["created_at"] = pd.to_datetime(
    evaluation_df["created_at"], errors="coerce"
)

if "timestamp" in decision_df.columns:
    decision_df["timestamp"] = pd.to_datetime(
        decision_df["timestamp"], errors="coerce"
    )

if "timestamp" in memory_df.columns:
    memory_df["timestamp"] = pd.to_datetime(
        memory_df["timestamp"], errors="coerce"
    )

for column in ["DO", "Temperature", "pH"]:
    sensor_df[column] = pd.to_numeric(
        sensor_df[column], errors="coerce"
    )

sensor_df = sensor_df.dropna(
    subset=["created_at"]
).sort_values("created_at")

evaluation_df = evaluation_df.dropna(
    subset=["created_at"]
).sort_values("created_at")


# --------------------------------------------------
# COMMON METRICS
# --------------------------------------------------

total_readings = len(sensor_df)

accepted_readings = (
    evaluation_df["processing_status"]
    .astype(str).str.upper().eq("ACCEPTED").sum()
)

rejected_readings = (
    evaluation_df["processing_status"]
    .astype(str).str.upper().eq("REJECTED").sum()
)

warning_count = (
    evaluation_df["warning_triggered"]
    .astype(str).str.lower().eq("true").sum()
)

provisional_count = (
    evaluation_df["provisional"]
    .astype(str).str.lower().eq("true").sum()
    if "provisional" in evaluation_df.columns
    else 0
)

aerator_on_count = (
    evaluation_df["aerator_on"]
    .astype(str).str.lower().eq("true").sum()
)

safety_override_count = (
    evaluation_df["persistent_low_do_override"]
    .astype(str).str.lower().eq("true").sum()
    if "persistent_low_do_override" in evaluation_df.columns
    else 0
)

average_do = sensor_df["DO"].mean()
average_temperature = sensor_df["Temperature"].mean()
average_ph = sensor_df["pH"].mean()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Dashboard Navigation")

page = st.sidebar.radio(
    "Select Section",
    [
        "Overview",
        "Sensor Monitoring",
        "Agent Decisions",
        "Agent Activity",
        "Evaluation Analysis",
        "Agent Demo"
    ]
)

st.sidebar.divider()

st.sidebar.caption("PondGuard System")

st.sidebar.info(
    "Historical evaluation data and local Agent logs are displayed "
    "separately. This system is not connected to a live physical pond."
)

if st.sidebar.button("Refresh Dashboard", width="stretch"):
    st.cache_data.clear()
    st.rerun()


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.header("System Overview")

    st.info(
        "Historical Evaluation Dataset: July 20–31, 2021. "
        "These are replay results, not live sensor measurements."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Readings", f"{total_readings:,}")
    col2.metric("Accepted Readings", f"{accepted_readings:,}")
    col3.metric("Rejected Readings", f"{rejected_readings:,}")
    col4.metric("Warning Detections", f"{warning_count:,}")

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Average DO", f"{average_do:.2f}")
    col2.metric("Average Temperature", f"{average_temperature:.2f} °C")
    col3.metric("Average pH", f"{average_ph:.2f}")
    col4.metric("Aerator ON Readings", f"{aerator_on_count:,}")

    st.divider()

    st.subheader("Historical Dissolved Oxygen")

    figure = px.line(
        sensor_df,
        x="created_at",
        y="DO",
        title="Dissolved Oxygen Over Time",
        labels={
            "created_at": "Timestamp",
            "DO": "Dissolved Oxygen"
        }
    )

    figure.update_layout(height=420, hovermode="x unified")
    st.plotly_chart(figure, width="stretch")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Agent Warning Categories")

        warning_chart = px.histogram(
            evaluation_df,
            x="warning_state",
            color="warning_state",
            title="Warning State Distribution"
        )

        warning_chart.update_layout(showlegend=False, height=350)
        st.plotly_chart(warning_chart, width="stretch")

    with col2:

        st.subheader("Agent Actions")

        action_counts = (
            evaluation_df["agent_action"]
            .value_counts()
            .reset_index()
        )

        action_counts.columns = ["Agent Action", "Count"]

        action_chart = px.bar(
            action_counts,
            x="Agent Action",
            y="Count",
            title="Autonomous Agent Action Distribution"
        )

        action_chart.update_layout(height=350)
        st.plotly_chart(action_chart, width="stretch")

    st.subheader("Safety Override")

    st.metric(
        "Persistent Low DO Overrides",
        f"{safety_override_count:,}"
    )


# --------------------------------------------------
# SENSOR MONITORING
# --------------------------------------------------

elif page == "Sensor Monitoring":

    st.header("Historical Sensor Monitoring")

    st.caption(
        "Explore the original sensor dataset used in evaluation."
    )

    selected_parameter = st.selectbox(
        "Select Sensor Parameter",
        ["DO", "Temperature", "pH"]
    )

    figure = px.line(
        sensor_df,
        x="created_at",
        y=selected_parameter,
        title=f"{selected_parameter} Historical Trend"
    )

    figure.update_layout(height=500, hovermode="x unified")
    st.plotly_chart(figure, width="stretch")

    st.subheader("Sensor Statistics")

    statistics = sensor_df[
        ["DO", "Temperature", "pH"]
    ].describe().T

    st.dataframe(statistics, width="stretch")

    st.subheader("Recent Historical Readings")

    st.dataframe(
        sensor_df.tail(100).sort_values(
            "created_at", ascending=False
        ),
        width="stretch"
    )


# --------------------------------------------------
# AGENT DECISIONS
# --------------------------------------------------

elif page == "Agent Decisions":

    st.header("Autonomous Agent Decisions")

    st.caption(
        "Decisions generated by replaying the historical dataset "
        "through the PondGuard Agent."
    )

    action_counts = (
        evaluation_df["agent_action"]
        .value_counts()
        .reset_index()
    )

    action_counts.columns = ["Agent Action", "Count"]

    figure = px.bar(
        action_counts,
        x="Agent Action",
        y="Count",
        color="Agent Action",
        title="Agent Decision Distribution"
    )

    figure.update_layout(height=400)
    st.plotly_chart(figure, width="stretch")

    st.subheader("Warning Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Warnings", f"{warning_count:,}")
    col2.metric("Provisional Warnings", f"{provisional_count:,}")
    col3.metric("Safety Overrides", f"{safety_override_count:,}")

    st.subheader("Decision History")

    selected_action = st.selectbox(
        "Filter by Agent Action",
        ["ALL"] + sorted(
            evaluation_df["agent_action"]
            .dropna().astype(str).unique().tolist()
        )
    )

    filtered_df = evaluation_df.copy()

    if selected_action != "ALL":
        filtered_df = filtered_df[
            filtered_df["agent_action"].astype(str) == selected_action
        ]

    display_columns = [
        "created_at",
        "current_do",
        "processing_status",
        "warning_state",
        "warning_triggered",
        "agent_action",
        "aerator_on",
        "decision_reason"
    ]

    available_columns = [
        column for column in display_columns
        if column in filtered_df.columns
    ]

    st.dataframe(
        filtered_df[available_columns].tail(200).sort_values(
            "created_at", ascending=False
        ),
        width="stretch",
        hide_index=True
    )


# --------------------------------------------------
# CURRENT AGENT ACTIVITY
# --------------------------------------------------

elif page == "Agent Activity":

    st.header("Current Agent Activity Logs")

    st.warning(
        "These records come from previous local Agent executions. "
        "They are not automatically updated by historical replay."
    )

    col1, col2 = st.columns(2)

    col1.metric("Decision Log Records", f"{len(decision_df):,}")
    col2.metric("Memory Log Records", f"{len(memory_df):,}")

    st.divider()

    st.subheader("Latest Agent Decisions")

    if not decision_df.empty:

        st.dataframe(
            decision_df.tail(100).sort_values(
                "timestamp", ascending=False
            ),
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No Agent decision records are available.")

    st.divider()

    st.subheader("Agent Memory")

    if not memory_df.empty:

        st.dataframe(
            memory_df.tail(50).sort_values(
                "timestamp", ascending=False
            ),
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No Agent memory records are available.")


# --------------------------------------------------
# EVALUATION ANALYSIS
# --------------------------------------------------

elif page == "Evaluation Analysis":

    st.header("PondGuard Evaluation Analysis")

    st.caption(
        "Comparison between the always-OFF baseline "
        "and the PondGuard Agent replay."
    )

    st.warning(
        "The VirtualAerator changes only its simulated ON/OFF state. "
        "Physical aeration-induced DO improvement has not been measured."
    )

    st.subheader("Baseline vs PondGuard")

    st.dataframe(
        comparison_df,
        width="stretch",
        hide_index=True
    )

    if (
        "strategy" in comparison_df.columns
        and "aerator_on_readings" in comparison_df.columns
    ):

        figure = px.bar(
            comparison_df,
            x="strategy",
            y="aerator_on_readings",
            color="strategy",
            title="Aerator ON Readings by Strategy"
        )

        figure.update_layout(height=400)
        st.plotly_chart(figure, width="stretch")

    st.subheader("Evaluation Integrity")

    integrity_data = {
        "Metric": [
            "Sensor dataset rows",
            "Evaluation result rows",
            "Accepted readings",
            "Rejected readings",
            "Warning detections",
            "Provisional warnings",
            "Aerator ON readings",
            "Safety overrides"
        ],
        "Value": [
            total_readings,
            len(evaluation_df),
            accepted_readings,
            rejected_readings,
            warning_count,
            provisional_count,
            aerator_on_count,
            safety_override_count
        ]
    }

    st.dataframe(
        pd.DataFrame(integrity_data),
        width="stretch",
        hide_index=True
    )

    if total_readings == len(evaluation_df):

        st.success(
            "PASS: Sensor dataset and evaluation result row counts match."
        )

    else:

        st.error(
            "WARNING: Sensor dataset and evaluation result row counts differ."
        )

    st.info(
        "Research limitation: DO thresholds and warning flags are exploratory. "
        "They have not been independently validated against fish-safety "
        "labels or physical pond experiments."
    )


# --------------------------------------------------
# AGENT DEMONSTRATION
# --------------------------------------------------

elif page == "Agent Demo":

    st.header("PondGuard End-to-End Agent Demonstration")

    st.markdown(
        """
        This demonstration uses the existing PondGuard Agent.

        It simulates sensor readings, validates them, evaluates warnings,
        activates the virtual aerator and checks recovery conditions.
        """
    )

    st.warning(
        "Demonstration mode: sensor readings are simulated and the aerator "
        "is virtual. This does not control physical pond equipment."
    )

    st.divider()

    st.subheader("Demonstration Scenarios")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Scenario 1 — Low DO Warning**")
        st.write("Previous DO: 5.0")
        st.write("Current DO: 3.5")
        st.write("Expected action: ACTIVATE_AERATOR")

    with col2:

        st.markdown("**Scenario 2 — Recovery**")
        st.write("Five consecutive normal readings")
        st.write("Expected action: DEACTIVATE_AERATOR")

    st.divider()

    if st.button(
        "▶ Start Agent Demonstration",
        type="primary",
        width="stretch"
    ):

        adapter = None
        captured_output = StringIO()
        demonstration_results = []
        error_message = None

        try:

            with redirect_stdout(captured_output):

                adapter = EvaluationAgentAdapter()
                agent = adapter.agent

                # Low DO warning scenario
                warning_reading = SensorReading(
                    previous_do=5.0,
                    current_do=3.5,
                    gap_seconds=24
                )

                decision = agent.process_reading(warning_reading)

                demonstration_results.append({
                    "Step": "Low DO Detection",
                    "Previous DO": 5.0,
                    "Current DO": 3.5,
                    "Warning State": (
                        decision.state.value
                        if decision is not None else "REJECTED"
                    ),
                    "Agent Action": agent.last_agent_action,
                    "Aerator ON": agent.aerator.status.is_on
                })

                # Recovery scenario
                recovery_values = [4.5, 4.6, 4.7, 4.8, 4.9]
                previous_do = 3.5

                for index, current_do in enumerate(
                    recovery_values, start=1
                ):

                    reading = SensorReading(
                        previous_do=previous_do,
                        current_do=current_do,
                        gap_seconds=24
                    )

                    decision = agent.process_reading(reading)

                    demonstration_results.append({
                        "Step": f"Recovery Reading {index}",
                        "Previous DO": previous_do,
                        "Current DO": current_do,
                        "Warning State": (
                            decision.state.value
                            if decision is not None else "REJECTED"
                        ),
                        "Agent Action": agent.last_agent_action,
                        "Aerator ON": agent.aerator.status.is_on
                    })

                    previous_do = current_do

                final_action = agent.last_agent_action
                final_aerator_status = agent.aerator.status.is_on

                if (
                    demonstration_results[0]["Agent Action"]
                    != "ACTIVATE_AERATOR"
                ):
                    raise RuntimeError(
                        "Agent did not activate the aerator as expected."
                    )

                if final_action != "DEACTIVATE_AERATOR":
                    raise RuntimeError(
                        "Agent did not confirm recovery as expected."
                    )

                if final_aerator_status:
                    raise RuntimeError(
                        "Virtual aerator remained ON after recovery."
                    )

        except Exception as error:

            error_message = str(error)

        finally:

            if adapter is not None:
                adapter.close()

        st.session_state["pondguard_demo_results"] = demonstration_results
        st.session_state["pondguard_demo_output"] = captured_output.getvalue()
        st.session_state["pondguard_demo_error"] = error_message

        st.rerun()

    # Display the latest demonstration results
    if "pondguard_demo_results" in st.session_state:

        st.divider()
        st.subheader("Demonstration Results")

        demo_error = st.session_state.get("pondguard_demo_error")

        if demo_error:

            st.error(f"Demonstration failed: {demo_error}")

        else:

            st.success(
                "PASS: Autonomous warning, aerator activation, "
                "recovery and deactivation completed."
            )

        results = st.session_state["pondguard_demo_results"]

        if results:

            results_df = pd.DataFrame(results)

            st.dataframe(
                results_df,
                width="stretch",
                hide_index=True
            )

            latest_result = results[-1]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Last Agent Action",
                latest_result["Agent Action"]
            )

            col2.metric(
                "Final Aerator Status",
                "ON" if latest_result["Aerator ON"] else "OFF"
            )

            col3.metric(
                "Processed Steps",
                len(results)
            )

            # Prepare timeline data
            timeline_df = results_df.copy()

            timeline_df["Sequence"] = range(
                1, len(timeline_df) + 1
            )

            timeline_df["Timeline"] = "Agent"

            st.subheader("Agent Decision Timeline")

            timeline_figure = px.scatter(
                timeline_df,
                x="Sequence",
                y="Timeline",
                color="Agent Action",
                text="Step",
                hover_data=[
                    "Previous DO",
                    "Current DO",
                    "Warning State",
                    "Agent Action",
                    "Aerator ON"
                ],
                title="Agent Actions During Demonstration"
            )

            timeline_figure.update_traces(
                marker_size=20,
                textposition="top center"
            )

            timeline_figure.update_layout(
                height=400,
                xaxis_title="Execution Sequence",
                yaxis_title="",
                yaxis=dict(
                    showticklabels=False,
                    showgrid=False,
                    zeroline=False
                ),
                xaxis=dict(
                    tickmode="linear",
                    dtick=1,
                    range=[0.5, len(timeline_df) + 0.5]
                ),
                hovermode="closest"
            )

            st.plotly_chart(
                timeline_figure,
                width="stretch"
            )

            # Show the aerator state transition
            st.subheader("Virtual Aerator State")

            state_df = timeline_df.copy()

            state_df["Aerator State"] = state_df[
                "Aerator ON"
            ].map({
                True: "ON",
                False: "OFF"
            })

            state_figure = px.scatter(
                state_df,
                x="Sequence",
                y="Aerator State",
                color="Aerator State",
                text="Step",
                hover_data=[
                    "Agent Action",
                    "Current DO"
                ],
                title="Aerator State Across Agent Decisions"
            )

            state_figure.update_traces(
                marker_size=18,
                textposition="top center"
            )

            state_figure.update_layout(
                height=350,
                xaxis_title="Execution Sequence",
                yaxis_title="Virtual Aerator",
                xaxis=dict(
                    tickmode="linear",
                    dtick=1,
                    range=[0.5, len(state_df) + 0.5]
                )
            )

            st.plotly_chart(
                state_figure,
                width="stretch"
            )

        with st.expander("View Agent Execution Logs"):

            st.code(
                st.session_state.get("pondguard_demo_output", ""),
                language="text"
            )

    else:

        st.info(
            "No demonstration has been run in this session. "
            "Press Start Agent Demonstration to begin."
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "PondGuard | Intelligent Fish Pond Monitoring System | "
    "Historical Evaluation and Simulated Agent Demonstration"
)
