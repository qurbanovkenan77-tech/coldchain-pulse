import json
import logging
import os
import signal
import time
from confluent_kafka import Producer
from pipeline.config import BOOTSTRAP, TOPIC
from pipeline.source import ColdChainSource

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
running = True

def stop(*_):
    global running
    running = False

def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    producer = Producer({"bootstrap.servers": BOOTSTRAP, "enable.idempotence": True,
                         "acks": "all", "client.id": "coldchain-source"})
    source = ColdChainSource(int(os.getenv("SOURCE_SEED", "77")))
    interval = float(os.getenv("EVENT_INTERVAL_SECONDS", "2"))
    if interval <= 0:
        raise ValueError("EVENT_INTERVAL_SECONDS must be positive")
    failures = []
    def delivered(error, message):
        if error:
            failures.append(str(error))
    while running:
        batch = source.batch()
        for event in batch:
            producer.produce(TOPIC, key=event["sensor_id"], value=json.dumps(event), on_delivery=delivered)
            producer.poll(0)
        pending = producer.flush(15)
        if pending or failures:
            raise RuntimeError(f"Kafka delivery failed: pending={pending}, errors={failures}")
        logging.info("Delivered %s events; tick=%s", len(batch), source.tick)
        until = time.monotonic() + interval
        while running and time.monotonic() < until:
            time.sleep(min(0.2, max(0, until-time.monotonic())))
    producer.flush(10)

if __name__ == "__main__":
    main()
