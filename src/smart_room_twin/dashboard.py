from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from smart_room_twin.anomaly import TwinHealth, detect_anomalies
from smart_room_twin.config import get_settings
from smart_room_twin.models import RoomTelemetry
from smart_room_twin.predictor import predict_next_energy, predict_next_temperature
from smart_room_twin.simulator import DEFAULT_CONTROL, SmartRoomSimulator
from smart_room_twin.storage import TwinStorage


st.set_page_config(
    page_title="Smart Room Digital Twin",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    settings = get_settings()
    storage = TwinStorage(settings.sqlite_path)

    st.title("Real-Time Digital Twin of a Smart Room")
    st.caption("Live room state, anomaly detection, health scoring, and short-horizon trend prediction.")

    control = render_controls(settings.control_path)
    history = storage.latest(limit=240)

    if not history:
        history = demo_history(settings.room_id, settings.control_path, samples=90)

    current = history[-1]
    health = detect_anomalies(current, history[:-1])
    render_status_row(current, health)
    render_room_twin(current, health)
    render_charts(history)
    render_predictions(history)
    render_alerts(health)

    st.sidebar.caption(f"Control mode: {control['occupancy_mode']}. Refresh interval: 2 seconds.")
    st_autorefresh()


def render_controls(control_path: Path) -> dict[str, object]:
    control = read_control(control_path)
    st.sidebar.header("Control Simulation")
    target_temperature = st.sidebar.slider(
        "Target temperature",
        min_value=18.0,
        max_value=30.0,
        value=float(control["target_temperature_c"]),
        step=0.5,
    )
    occupancy_mode = st.sidebar.radio(
        "Occupancy mode",
        options=["auto", "manual"],
        index=0 if control["occupancy_mode"] == "auto" else 1,
        horizontal=True,
    )
    manual_occupancy = st.sidebar.slider(
        "Manual occupancy",
        min_value=0,
        max_value=10,
        value=int(control["manual_occupancy"]),
        disabled=occupancy_mode != "manual",
    )
    inject_anomaly = st.sidebar.toggle("Inject anomaly", value=bool(control["inject_anomaly"]))

    updated = {
        "target_temperature_c": target_temperature,
        "occupancy_mode": occupancy_mode,
        "manual_occupancy": manual_occupancy,
        "inject_anomaly": inject_anomaly,
    }
    write_control(control_path, updated)
    return updated


def render_status_row(current: RoomTelemetry, health: TwinHealth) -> None:
    cols = st.columns(5)
    cols[0].metric("Health", health.status, f"{health.score}/100")
    cols[1].metric("Temperature", f"{current.temperature_c:.1f} C", f"Target {current.target_temperature_c:.1f} C")
    cols[2].metric("Humidity", f"{current.humidity_pct:.0f}%")
    cols[3].metric("Occupancy", current.occupancy)
    cols[4].metric("Energy", f"{current.energy_kw:.2f} kW")


def render_room_twin(current: RoomTelemetry, health: TwinHealth) -> None:
    st.subheader("Live Digital Twin State")
    left, right = st.columns([1.1, 1])
    with left:
        color = "#22c55e" if health.status == "Healthy" else "#f59e0b" if health.status == "Watch" else "#ef4444"
        st.markdown(
            f"""
            <div style="border:1px solid #d4d4d8;border-radius:8px;padding:18px;background:#ffffff">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:16px">
                <div>
                  <div style="font-size:14px;color:#52525b">Room</div>
                  <div style="font-size:30px;font-weight:700;color:#111827">{current.room_id}</div>
                </div>
                <div style="background:{color};color:white;border-radius:999px;padding:8px 14px;font-weight:700">{health.status}</div>
              </div>
              <hr style="border:none;border-top:1px solid #e5e7eb;margin:16px 0" />
              <div style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px">
                <div><b>HVAC</b><br>{current.hvac_mode.title()}</div>
                <div><b>CO2</b><br>{current.co2_ppm:.0f} ppm</div>
                <div><b>Light</b><br>{current.light_lux:.0f} lux</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.progress(health.score / 100)
        st.write(f"Last update: `{current.timestamp}`")
        st.write("The virtual room mirrors the latest physical state and evaluates behavior in real time.")


def render_charts(history: list[RoomTelemetry]) -> None:
    st.subheader("Live Telemetry")
    df = pd.DataFrame([point.to_dict() for point in history])
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    tab_temp, tab_energy, tab_air = st.tabs(["Temperature", "Energy", "Air Quality"])
    with tab_temp:
        fig = px.line(df, x="timestamp", y=["temperature_c", "target_temperature_c"], markers=False)
        fig.update_layout(yaxis_title="C", legend_title=None)
        st.plotly_chart(fig, use_container_width=True)
    with tab_energy:
        fig = px.line(df, x="timestamp", y=["energy_kw", "occupancy"], markers=False)
        fig.update_layout(yaxis_title="kW / people", legend_title=None)
        st.plotly_chart(fig, use_container_width=True)
    with tab_air:
        fig = px.line(df, x="timestamp", y=["humidity_pct", "co2_ppm"], markers=False)
        fig.update_layout(yaxis_title="% / ppm", legend_title=None)
        st.plotly_chart(fig, use_container_width=True)


def render_predictions(history: list[RoomTelemetry]) -> None:
    st.subheader("Prediction")
    next_temp = predict_next_temperature(history)
    next_energy = predict_next_energy(history)
    col1, col2 = st.columns(2)
    col1.metric("Next temperature estimate", "warming up" if next_temp is None else f"{next_temp:.1f} C")
    col2.metric("Next energy estimate", "collecting data" if next_energy is None else f"{next_energy:.2f} kW")


def render_alerts(health: TwinHealth) -> None:
    st.subheader("Anomaly Detection")
    if not health.alerts:
        st.success("No active anomalies detected.")
        return
    for alert in health.alerts:
        if alert.severity == "critical":
            st.error(f"{alert.code}: {alert.message}")
        else:
            st.warning(f"{alert.code}: {alert.message}")


def read_control(control_path: Path) -> dict[str, object]:
    if not control_path.exists():
        return DEFAULT_CONTROL.copy()
    try:
        with control_path.open("r", encoding="utf-8") as file:
            return DEFAULT_CONTROL | json.load(file)
    except (OSError, json.JSONDecodeError):
        return DEFAULT_CONTROL.copy()


def write_control(control_path: Path, control: dict[str, object]) -> None:
    control_path.parent.mkdir(parents=True, exist_ok=True)
    with control_path.open("w", encoding="utf-8") as file:
        json.dump(control, file, indent=2)


def demo_history(room_id: str, control_path: Path, samples: int) -> list[RoomTelemetry]:
    simulator = SmartRoomSimulator(room_id, control_path)
    return [simulator.next_reading() for _ in range(samples)]


def st_autorefresh() -> None:
    st.markdown(
        """
        <script>
          setTimeout(function(){ window.location.reload(); }, 2000);
        </script>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
