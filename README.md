# PondGuard
### Agentic AI-Based Smart Fish Pond Monitoring and Control System with MQTT Integration

PondGuard is a software-only smart fish pond monitoring and control prototype. It replays a historical real-world IoT dataset as a sensor stream, transports readings through MQTT, validates six sensor parameters, runs the PondGuard autonomous decision agent, simulates a virtual aerator, and presents results in one Streamlit dashboard.

No physical sensor or aerator hardware is connected.

## System Architecture

1. **Data Layer:** Historical IoT dataset → CSV replay / simulated sensor stream.
2. **MQTT Communication Layer:** Paho MQTT Publisher → Mosquitto Broker → MQTT Subscriber.
3. **Detection Layer:** Multi-sensor validation, data cleaning, DO analysis, warning classification, and pond-condition detection.
4. **AI Agent Layer:** PondGuard Agent analyzes readings, uses its decision policy and memory/state tools, and selects Keep / Alert / Control actions.
5. **Action & Output Layer:** Virtual Aerator ON / OFF / Maintain State, Telegram alerts, and event logging.
6. **User Interface Layer:** One Streamlit dashboard for historical evaluation and live MQTT event monitoring.
7. **Evaluation Layer:** Existing dataset evaluation artifacts plus MQTT event logs, agent statistics, and reports.

### Sensor policy

- Dissolved Oxygen (DO) is the authoritative input for aerator-control decisions.
- Temperature, Turbidity, pH, and Nitrate are independently validated and monitored.
- Ammonia is validated for data quality but excluded from Agent control decisions because its source values include quality issues.
- The aerator is a software simulation; no physical pond recovery is claimed.

## Technology Stack

- Python 3.10+
- Pandas and NumPy
- Paho MQTT 2.x
- Eclipse Mosquitto 2
- Streamlit and Plotly
- Optional Telegram Bot API
- Optional Google Gemini LLM explanation layer (`google-genai`)

## Project Structure

```text
PondGuard/
├── datasets/                 # Original source datasets (not redistributed)
├── outputs/                  # Processed dataset and offline evaluation artifacts
├── mosquitto/
│   └── mosquitto.conf        # Local development broker configuration
├── src/
│   ├── mqtt_config.py        # Shared MQTT settings and topics
│   ├── mqtt_publisher.py     # CSV replay → MQTT publisher
│   ├── mqtt_subscriber.py    # MQTT subscriber → PondGuard Agent
│   ├── multi_sensor_agent.py
│   ├── multi_sensor_validator.py
│   ├── agent_controller.py
│   ├── virtual_aerator.py
│   ├── telegram_notifier.py
│   ├── multisensor_evaluation_runner.py
│   └── multisensor_dashboard.py
├── tests/
├── docker-compose.yml
├── .env.example
├── requirements.txt
└── README.md
```

## Setup

Open PowerShell in the project root.

Install Python dependencies:

```powershell
python -m pip install -r requirements.txt
```

Copy the example environment file if you want to customize settings:

```powershell
Copy-Item .env.example .env
```

The application reads environment variables. A `.env` file is not loaded automatically; either set variables in PowerShell or use a dotenv loader if you add one. For the default local setup, no `.env` file is required.

## Run the MQTT System

Docker Desktop must be running. Start the local Mosquitto broker:

```powershell
docker compose up -d mosquitto
```

Terminal 1 — start the MQTT subscriber and Agent:

```powershell
python .\src\mqtt_subscriber.py
```

Terminal 2 — replay the processed historical dataset through MQTT:

```powershell
python .\src\mqtt_publisher.py --interval 0.5
```

For a short first test, publish only 100 readings:

```powershell
python .\src\mqtt_publisher.py --interval 0.1 --limit 100
```

The subscriber writes received readings, validation results, Agent decisions, and virtual aerator state changes to:

`outputs/mqtt_agent_events.jsonl`

Stop the broker when finished:

```powershell
docker compose down
```

The included local broker uses anonymous access but Docker binds its port to localhost only. This setup is for local development and must not be exposed to a network. The optional MQTT username/password variables are for connecting to an external broker that has matching authentication configured; they do not enable authentication on the included local broker.

## Run the Unified Dashboard

From the project root:

```powershell
python -m streamlit run .\src\multisensor_dashboard.py
```

The dashboard includes the existing offline dataset/evaluation views and a live MQTT event panel that refreshes every five seconds while the page is open. Start the broker, subscriber, and publisher to populate the live panel.

## Optional Gemini LLM Explanations

PondGuard can optionally use Google Gemini to explain the existing Agent's latest decision in plain language. This is an explanation/recommendation layer only:

- The deterministic PondGuard Agent remains the only component that decides the warning state and virtual-aerator action.
- Gemini cannot publish MQTT commands, change the aerator state, or override the Agent.
- If the API key is missing or the API is unavailable, the core MQTT/Agent workflow continues unchanged.
- Ammonia is explicitly identified as excluded from aerator-control decisions.

Create a Gemini API key in [Google AI Studio](https://aistudio.google.com/app/apikey), then set it in PowerShell before launching the dashboard:

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$env:GEMINI_MODEL="gemini-3.8-flash"
python -m streamlit run .\src\multisensor_dashboard.py
```

The dashboard's **Gemini Decision Explanation** section runs only when you press its button. The key is read from the process environment and must never be committed to Git. Gemini API usage may be subject to Google's quotas and pricing.

## Run Offline Evaluation

```powershell
python .\src\multisensor_evaluation_runner.py
```

This evaluates the existing processed dataset using the PondGuard Agent and writes CSV and text summary artifacts under `outputs/`.

## Optional Telegram Notifications

Set these environment variables in PowerShell before starting the subscriber:

```powershell
$env:PONDGUARD_TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
$env:PONDGUARD_TELEGRAM_CHAT_ID="YOUR_CHAT_ID"
```

Never commit real credentials. The `.env` file is ignored by Git.

## Tests

Run the focused MQTT tests:

```powershell
$env:PYTHONPATH="src"
python -m unittest discover -s tests -v
```

## Dataset and Reproducibility

The original source dataset is not redistributed in this repository. The selected processed Segment 31 dataset and offline evaluation outputs are included under `outputs/`. The CSV replay publisher uses that processed dataset by default.

The first row may be rejected by the existing Agent if its timestamp gap exceeds the configured safety limit. This is expected validation behavior; subsequent rows are processed using their recorded time gaps.

## Project Objective

PondGuard demonstrates an Agentic AI workflow for a real-world aquaculture problem: early detection of dissolved-oxygen risks and autonomous software-based aerator control decisions using a dataset-driven sensor replica.

---

**Project:** PondGuard  
**Category:** Agentic AI / IoT / Smart Aquaculture
