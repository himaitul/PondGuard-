
# PondGuard
### Agentic AI-Based Smart Fish Pond Monitoring and Control System

PondGuard is a software-based intelligent fish pond monitoring and control system designed to detect potentially dangerous water-quality conditions and autonomously respond to dissolved oxygen (DO) risks.

The system uses real-world sensor data, sensor validation, an Agentic AI decision-making workflow, a virtual aerator, and an integrated Streamlit dashboard.

## Key Features

- **Multi-Sensor Monitoring:** Monitors Dissolved Oxygen (DO), Temperature, Turbidity, pH, Ammonia, and Nitrate.
- **Sensor Validation:** Checks sensor readings and identifies invalid or unreliable data.
- **Agentic Decision-Making:** Analyzes sensor conditions and makes autonomous decisions.
- **Early Warning System:** Detects persistent low-oxygen conditions.
- **Virtual Aerator Control:** Simulates aerator activation and deactivation based on system decisions.
- **Recovery Detection:** Evaluates recovery conditions before stopping aeration.
- **Agent Memory and State Management:** Maintains decision history and system state.
- **Telegram Notifications:** Supports optional Telegram alerts.
- **Interactive Dashboard:** Provides sensor monitoring, evaluation results, and system visualization.

## System Architecture

The system follows this workflow:

1. Sensor Dataset
2. Data Processing and Sensor Validation
3. Agentic AI Analysis
4. Autonomous Decision-Making
5. Virtual Aerator Control
6. Dashboard and Telegram Notifications

## Technology Stack

- Python
- Pandas
- NumPy
- Streamlit
- Plotly
- Telegram Bot API

## Project Structure

```text
PondGuard/
├── datasets/
├── outputs/
├── src/
│   ├── agent_controller.py
│   ├── agent_memory_logger.py
│   ├── agent_state_manager.py
│   ├── multi_sensor_agent.py
│   ├── multi_sensor_validator.py
│   ├── multisensor_dashboard.py
│   ├── sensor_validator.py
│   ├── telegram_notifier.py
│   ├── virtual_aerator.py
│   ├── warning_policy.py
│   └── recovery_policy.py
├── end_to_end_demo.py
├── requirements.txt
└── README.md
```

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/PondGuard.git
cd PondGuard
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Run the Dashboard

From the project root directory:

```bash
python -m streamlit run src/multisensor_dashboard.py
```

The dashboard will open in your web browser.

## Run the End-to-End Demonstration

```bash
python src/end_to_end_demo.py
```

The demonstration illustrates sensor input, validation, warning detection, virtual aerator activation, recovery detection, and deactivation.

## Dataset and Evaluation

PondGuard uses real-world sensor data for monitoring and evaluation.

Selected processed datasets and evaluation outputs are provided in the `outputs/` directory.

The original source dataset is not included in this repository. Refer to `datasets/README.md` for dataset placement information.

## Important Notes

- The aerator is a software simulation. No physical sensor or aerator hardware is connected.
- Dissolved Oxygen (DO) is the authoritative parameter for aerator control decisions.
- Ammonia is monitored but excluded from agent control decisions due to data-quality concerns.
- Telegram notifications are optional and require a bot token configured through an environment variable named `PONDGUARD_TELEGRAM_BOT_TOKEN`.
- Never commit API tokens, passwords, or other secrets to GitHub.

## Project Objective

The objective of PondGuard is to demonstrate how Agentic AI can support intelligent fish pond monitoring through autonomous analysis, decision-making, and simulated control actions.

---

**Project:** PondGuard  
**Category:** Agentic AI / IoT / Smart Aquaculture
