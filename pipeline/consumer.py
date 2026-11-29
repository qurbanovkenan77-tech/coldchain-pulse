import argparse
import json
import logging
import signal
from confluent_kafka import Consumer, KafkaError, KafkaException
from psycopg.rows import dict_row
from pipeline.config import BOOTSTRAP, TOPIC
from pipeline.db import connect, EVENT_FIELDS
from pipeline.model import derive, WINDOW

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
running = True

def stop(*_):
    global running
    running = False

def store_raw(conn, event):
    placeholders = ",".join(["%s"] * len(EVENT_FIELDS))
    conn.execute(f"INSERT INTO sensor_events ({','.join(EVENT_FIELDS)}) VALUES ({placeholders}) ON CONFLICT (event_id) DO NOTHING",
                 [event[k] for k in EVENT_FIELDS])

def store_analysis(conn, event):
    # Same Kafka key always reaches the same partition: one group member owns a sensor.
    if conn.execute("SELECT 1 FROM sensor_analytics WHERE event_id = %s", (event["event_id"],)).fetchone():
        return
    history = conn.execute("SELECT * FROM sensor_analytics WHERE sensor_id = %s ORDER BY sample_count DESC LIMIT %s",
                           (event["sensor_id"], WINDOW-1)).fetchall()
    result = derive(event, history)
    columns = list(result)
    conn.execute(f"INSERT INTO sensor_analytics ({','.join(columns)}) VALUES ({','.join(['%s'] * len(columns))}) ON CONFLICT (event_id) DO NOTHING",
                 list(result.values()))

def main(mode):
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    group = {"raw": "coldchain-storage-v1", "analytics": "coldchain-analytics-v1"}[mode]
    consumer = Consumer({"bootstrap.servers": BOOTSTRAP, "group.id": group,
                         "auto.offset.reset": "earliest", "enable.auto.commit": False,
                         "enable.auto.offset.store": False})
    consumer.subscribe([TOPIC])
    logging.info("Started mode=%s group=%s topic=%s", mode, group, TOPIC)
    try:
        with connect() as conn:
            conn.row_factory = dict_row
            while running:
                msg = consumer.poll(1)
                if msg is None:
                    continue
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    raise KafkaException(msg.error())
                event = json.loads(msg.value())
                with conn.transaction():
                    (store_raw if mode == "raw" else store_analysis)(conn, event)
                # Database commit precedes Kafka offset commit. Replayed IDs are deduplicated.
                consumer.commit(message=msg, asynchronous=False)
                logging.info("Stored %s sensor=%s partition=%s offset=%s", mode, event["sensor_id"], msg.partition(), msg.offset())
    finally:
        consumer.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["raw", "analytics"])
    main(parser.parse_args().mode)
