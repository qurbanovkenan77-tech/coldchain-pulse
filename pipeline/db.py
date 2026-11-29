from pathlib import Path
import psycopg
from pipeline.config import database_url

EVENT_FIELDS = ("event_id", "occurred_at", "sensor_id", "facility", "cargo_type",
                "temperature_c", "humidity_pct", "door_open", "battery_pct", "scenario")

def connect():
    return psycopg.connect(database_url())

def initialize():
    with connect() as conn:
        conn.execute(Path(__file__).with_name("schema.sql").read_text())

if __name__ == "__main__":
    initialize()
    print("Database schema ready")
