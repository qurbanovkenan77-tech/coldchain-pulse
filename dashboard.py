"""Read-only dashboard. All derived values are stored by the analytics consumer."""
from datetime import datetime, timezone
import altair as alt
import pandas as pd
import psycopg
import streamlit as st
from pipeline.db import connect

alt.data_transformers.disable_max_rows()

st.set_page_config(page_title="ColdChain Pulse", page_icon="🧊", layout="wide")
st.markdown("<style>.block-container{padding-top:2rem}div[data-testid='stMetric']{background:#162231;padding:1rem;border-radius:10px}</style>", unsafe_allow_html=True)
st.caption("COLDCHAIN PULSE / LIVE OPERATIONS")
st.title("Keep the cold chain intact.")
st.write("Refrigerated depot telemetry · Apache Kafka → PostgreSQL → Streamlit")
with st.sidebar:
    st.header("Control room")
    facility = st.selectbox("Facility", ["All facilities", "North depot", "Harbor depot"])
    minutes = st.select_slider("Chart history", options=[5, 10, 15, 30, 60], value=15)
    st.info("Synthetic telemetry. Eight sensors report every two seconds. Door openings and compressor failures repeat automatically.")
    st.caption("Demo policy: acceptable storage range 2–8 °C. This is a teaching scenario, not a food safety specification.")
    st.markdown("**How to read the model**\n\nThe next-reading baseline uses only earlier readings. A residual ≥ 3σ becomes a sequence alert after 20 warm-up readings. The mean uses the latest 20 readings per sensor.")
    st.caption("Two independent Kafka consumer groups persist raw and derived results. This page only queries PostgreSQL.")

@st.fragment(run_every="2s")
def live():
    where = "" if facility == "All facilities" else " AND facility = %s"
    args = [] if facility == "All facilities" else [facility]
    try:
        with connect() as conn:
            totals = conn.execute("SELECT count(*), max(occurred_at) FROM sensor_events WHERE TRUE"+where, args).fetchone()
            raw = pd.DataFrame(conn.execute("SELECT occurred_at, sensor_id, facility, temperature_c, humidity_pct, door_open, battery_pct, scenario FROM sensor_events WHERE occurred_at > now() - (%s * interval '1 minute')"+where+" ORDER BY occurred_at", [minutes]+args).fetchall(), columns=["occurred_at","sensor_id","facility","temperature_c","humidity_pct","door_open","battery_pct","scenario"])
            analytics = pd.DataFrame(conn.execute("SELECT occurred_at, sensor_id, temperature_c, rolling_mean_c, forecast_c, anomaly_score, model_ready, threshold_alert, sequence_anomaly, alert_reason FROM sensor_analytics WHERE occurred_at > now() - (%s * interval '1 minute')"+where+" ORDER BY occurred_at", [minutes]+args).fetchall(), columns=["occurred_at","sensor_id","temperature_c","rolling_mean_c","forecast_c","anomaly_score","model_ready","threshold_alert","sequence_anomaly","alert_reason"])
    except psycopg.Error:
        st.error("Database unavailable. Check PostgreSQL and DATABASE_URL; this dashboard never substitutes generated data.")
        return
    if raw.empty:
        st.warning("Waiting for recent readings. Start the producer and both consumers with docker compose up -d.")
        return
    last = raw.groupby("sensor_id", sort=False).tail(1)
    age = (datetime.now(timezone.utc)-totals[1]).total_seconds()
    if age > 10:
        st.warning(f"Stream is stale: latest event is {age:.0f}s old.")
    else:
        st.success(f"Live · newest database event {max(0,age):.1f}s ago · refresh every 2s")
    cols = st.columns(4)
    cols[0].metric("Stored readings", f"{totals[0]:,}")
    cols[1].metric("Active sensors · last 10s", raw[raw.occurred_at > pd.Timestamp.now(tz="UTC")-pd.Timedelta(seconds=10)].sensor_id.nunique())
    cols[2].metric("Latest mean temperature", f"{last.temperature_c.mean():.2f} °C")
    cols[3].metric("Sensors outside 2–8 °C", int(((last.temperature_c<2)|(last.temperature_c>8)).sum()))
    st.subheader("Temperature across the fleet")
    chart = alt.Chart(raw).mark_line().encode(x=alt.X("occurred_at:T", title="Event time (UTC)", scale=alt.Scale(type="utc")), y=alt.Y("temperature_c:Q", title="Temperature (°C)", scale=alt.Scale(zero=False)), color=alt.Color("sensor_id:N",title="Sensor"), tooltip=["occurred_at:T","sensor_id:N","temperature_c:Q","scenario:N"])
    bounds = alt.Chart(pd.DataFrame({"limit":[2,8]})).mark_rule(color="#f5aa56", strokeDash=[5,5]).encode(y="limit:Q")
    st.altair_chart(chart+bounds, use_container_width=True)
    left,right=st.columns(2)
    with left:
        st.subheader("Latest temperature by sensor")
        st.altair_chart(alt.Chart(last).mark_bar().encode(x=alt.X("sensor_id:N", title="Sensor"), y=alt.Y("temperature_c:Q", title="Temperature (°C)"), color=alt.Color("facility:N",title="Depot"), tooltip=["sensor_id","temperature_c","scenario"]), use_container_width=True)
    with right:
        st.subheader("Humidity and door openings")
        st.altair_chart(alt.Chart(raw).mark_circle(opacity=0.45).encode(x=alt.X("occurred_at:T",title="Event time (UTC)", scale=alt.Scale(type="utc")), y=alt.Y("humidity_pct:Q",title="Humidity (%)"), color=alt.Color("door_open:N",title="Door open"), tooltip=["sensor_id","humidity_pct","door_open"]), use_container_width=True)
    st.divider()
    st.subheader("Stream processing · saved rolling means and sequential predictions")
    if analytics.empty:
        st.warning("Raw readings are arriving; waiting for the analytics consumer.")
    else:
        sensor = st.selectbox("Inspect a sensor", sorted(analytics.sensor_id.unique()), key="model_sensor")
        selected = analytics[analytics.sensor_id == sensor]
        long = selected.melt(id_vars=["occurred_at"], value_vars=["temperature_c","rolling_mean_c","forecast_c"], var_name="series", value_name="temperature")
        st.altair_chart(alt.Chart(long).mark_line().encode(x=alt.X("occurred_at:T",title="Event time (UTC)", scale=alt.Scale(type="utc")), y=alt.Y("temperature:Q",title="Temperature (°C)", scale=alt.Scale(zero=False)), color="series:N",tooltip=["occurred_at:T","series:N","temperature:Q"]), use_container_width=True)
        st.caption("Forecast is calculated before seeing the current reading. Rolling mean and predictions are read directly from sensor_analytics.")
        scores = alt.Chart(selected).mark_line(color="#b798ff").encode(x=alt.X("occurred_at:T",title="Event time (UTC)", scale=alt.Scale(type="utc")), y=alt.Y("anomaly_score:Q",title="Standardized prediction error"),tooltip=["occurred_at:T","anomaly_score:Q","model_ready:N"])
        cutoff=alt.Chart(pd.DataFrame({"cutoff":[3]})).mark_rule(color="#f5aa56",strokeDash=[4,4]).encode(y="cutoff:Q")
        st.altair_chart(scores+cutoff,use_container_width=True)
        alerts=analytics[analytics.threshold_alert | analytics.sequence_anomaly].sort_values("occurred_at",ascending=False)
        st.write(f"**{len(alerts):,} alert readings in the selected history** · a sustained incident can trigger multiple readings.")
        st.dataframe(alerts[["occurred_at","sensor_id","temperature_c","anomaly_score","alert_reason"]].head(30),hide_index=True,use_container_width=True)
    with st.expander("Recent raw events · verify the source fields"):
        st.dataframe(raw.sort_values("occurred_at",ascending=False).head(40),hide_index=True,use_container_width=True)
    st.caption(f"Database queried at {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%S} UTC · all timestamps stored with timezone")

live()
