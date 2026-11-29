import os

TOPIC = os.getenv("KAFKA_TOPIC", "coldchain.telemetry.v1")
BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")

def database_url():
    return os.environ["DATABASE_URL"]
