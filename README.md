# Real-Time Digital Twin of a Smart Room with Anomaly Detection

A production-ready mini digital twin project that simulates a smart building room, streams sensor telemetry through MQTT, processes the data, detects anomalies, stores the room state, exposes a REST API, and visualizes the live twin in a Streamlit dashboard.

## What This Demonstrates

- Real-time IoT architecture with simulated sensors and MQTT
- Digital twin state modeling for a smart room
- Data processing and SQLite persistence
- FastAPI REST service for state, history, health, and control
- Rule-based anomaly detection and system health scoring
- Live dashboard with controls, alerts, trends, and prediction
- Containerized deployment with Docker Compose

## Architecture

```text
Simulated Sensors (Python)
   -> MQTT Broker (Mosquitto)
   -> Data Processor (Python)
   -> SQLite State Store
   -> Digital Twin Dashboard (Streamlit)
   -> REST API (FastAPI)
   -> Anomaly Detection + Alerts + Prediction
```

## Features

- Simulates temperature, humidity, occupancy, CO2, light level, HVAC status, and energy usage.
- Publishes telemetry every 1-2 seconds to MQTT.
- Consumes telemetry and stores it in SQLite.
- Exposes REST endpoints for external systems:
  - `GET /state`
  - `GET /history`
  - `GET /health`
  - `POST /control`
- Detects:
  - high temperature
  - high humidity
  - high CO2
  - high energy usage while unoccupied
  - sudden temperature or energy spikes
- Shows a live room twin with:
  - current values
  - health score
  - alerts
  - time-series charts
  - predicted next temperature and energy trend
  - control simulation for target temperature and occupancy mode

## Quick Start

### Option 1: Full IoT Pipeline with Docker

```powershell
docker compose up --build
```

Then open the dashboard:

```text
http://localhost:8501
```

Open the REST API docs:

```text
http://localhost:8000/docs
```

### Option 2: Local Streamlit Demo

Install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run only the dashboard:

```powershell
$env:PYTHONPATH="src"
python -m streamlit run src/smart_room_twin/dashboard.py
```

The dashboard will generate demo telemetry if the database has no live MQTT data yet.

### Option 3: Local MQTT Pipeline

Set the module path:

```powershell
$env:PYTHONPATH="src"
```

Start an MQTT broker such as Mosquitto on port `1883`, then run:

```powershell
python -m smart_room_twin.processor
```

In another terminal:

```powershell
python -m smart_room_twin.simulator
```

In another terminal:

```powershell
python -m streamlit run src/smart_room_twin/dashboard.py
```

In another terminal, run the API:

```powershell
python -m uvicorn smart_room_twin.api:app --reload
```

## REST API

Start the API:

```powershell
$env:PYTHONPATH="src"
python -m uvicorn smart_room_twin.api:app --reload
```

Endpoints:

```text
GET  /state       Current room state plus health
GET  /history     Recent telemetry points
GET  /health      Current health score and alerts
POST /control     Update target temperature, occupancy mode, or anomaly injection
```

Example control request:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/control -ContentType "application/json" -Body '{"target_temperature_c":22,"occupancy_mode":"manual","manual_occupancy":0}'
```

## Configuration

Copy `.env.example` to `.env` or set environment variables directly.

| Variable | Default | Purpose |
| --- | --- | --- |
| `MQTT_HOST` | `localhost` | MQTT broker host |
| `MQTT_PORT` | `1883` | MQTT broker port |
| `MQTT_TOPIC` | `smart-room/telemetry` | Telemetry topic |
| `SQLITE_PATH` | `data/smart_room.db` | SQLite database path |
| `CONTROL_PATH` | `data/control.json` | Dashboard and API control file |
| `SIM_INTERVAL_SECONDS` | `1.5` | Simulation publish interval |
| `ROOM_ID` | `room-101` | Digital twin room identifier |

## Project Structure

```text
.
|-- src/smart_room_twin/
|   |-- api.py           # FastAPI REST API
|   |-- anomaly.py       # Health scoring and anomaly detection
|   |-- config.py        # Environment-driven settings
|   |-- control.py       # Shared simulation control file handling
|   |-- dashboard.py     # Streamlit digital twin dashboard
|   |-- models.py        # Typed telemetry model
|   |-- predictor.py     # Lightweight trend prediction
|   |-- processor.py     # MQTT consumer and persistence worker
|   |-- simulator.py     # Smart room sensor simulator
|   `-- storage.py       # SQLite access layer
|-- tests/
|-- docker-compose.yml
|-- Dockerfile
`-- requirements.txt
```

## Interview Pitch

> I built a mini digital twin of a smart room where I simulated real-time sensor data, streamed it using MQTT, exposed the twin through FastAPI, and created a live dashboard that mirrors the system state. I also implemented anomaly detection to identify inefficiencies and unusual patterns.

## Production-Ready Details

- Clear separation between simulation, processing, storage, API, intelligence, and UI layers.
- Environment-based configuration.
- Containerized services for broker, simulator, processor, API, and dashboard.
- MQTT reconnect delays, structured logging, safe message processing, and SQLite retry handling.
- Health checks and persistent volume for runtime data.
- Deterministic unit tests for anomaly detection, control validation, message processing, and telemetry generation.
- Graceful dashboard fallback for demos without requiring the full pipeline.

## Tests

```powershell
pytest
```
