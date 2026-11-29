# ColdChain Pulse

**[Open the live dashboard](https://coldchain-pulse-229205127.northcentralus.cloudapp.azure.com)** · Hosted on an Azure for Students Linux VM with HTTPS. The pipeline runs independently of the development laptop. Hosting consumes student credit and stops if the protected credit is exhausted. See [DEPLOYMENT.md](DEPLOYMENT.md).

A refrigerated-depot operations dashboard that identifies warming cargo before a sustained temperature excursion. Eight simulated sensors send correlated readings through a real Apache Kafka broker; two independent consumers persist observations and causal analytics in PostgreSQL. Streamlit reads only PostgreSQL and refreshes every two seconds.

![Public Streamlit dashboard with live telemetry](evidence/public-dashboard.png)

**Scheduled hosting cutoff:** January 1, 2027 at 00:00 New York time, after December 31. The active server timer deallocates the VM; the dashboard will be offline after that cutoff. [Cutoff verification](evidence/cutoff-summary.json).

## 1. Run it

Install Docker Desktop (Mac/Windows) or Docker Engine with the Compose plugin (Linux). Start Docker. Allow roughly 4 GB available memory and several GB of disk. No Python installation or data API key is required.

```bash
git clone https://github.com/qurbanovkenan77-tech/coldchain-pulse.git
cd coldchain-pulse
bash scripts/start.sh
```

The script creates an ignored `.env` containing a random database password and runs `docker compose up -d --build`. On a first run it downloads images and packages. Wait for `docker compose ps` to show healthy Kafka, PostgreSQL, and dashboard containers. Initialization services intentionally exit with code 0. Open **http://localhost:8501**. On the development laptop port 8501 was occupied, so its `.env` uses **http://localhost:8502**.

If needed, edit `DASHBOARD_PORT=8502` in `.env` and run `docker compose up -d dashboard`. Containers still communicate using internal port 8501. Both consumers start automatically. To start only the producer after initial setup: `docker compose up -d producer`.

```bash
docker compose ps
docker compose logs --tail 10 producer raw-consumer analytics-consumer
```

## 2. Story, source, and event contract

We monitor two depots, each with four refrigerated cargo sensors. This is **synthetic data, not real sensor observations**. The domain is refrigerated storage, not online-store orders. A seeded stochastic generator maintains each sensor's temperature across time. It moves toward a time-varying refrigeration set point with Gaussian measurement noise. Door openings warm one sensor briefly; a compressor failure warms another for longer. Humidity depends on door state; battery charge slowly decreases.

Eight readings are emitted per batch with a two-second pause plus Kafka delivery time. The generator runs indefinitely without user interaction. In each 120-batch cycle, sensor CC-03 opens its door at batches 30–37 and CC-06 experiences compressor failure at batches 55–84. The cycle repeats; it is long enough for a five-minute demo and continues beyond it. UUIDs remain unique across producer restarts. The random seed makes values reproducible; timestamps and IDs are generated at runtime.

| Field | PostgreSQL type | Meaning |
|---|---|---|
| event_id | UUID primary key | Globally unique reading identifier |
| occurred_at | TIMESTAMPTZ | UTC source timestamp |
| sensor_id | TEXT | Sensor category and Kafka key |
| facility | TEXT | North depot or Harbor depot |
| cargo_type | TEXT | Dairy or Fresh produce |
| temperature_c | DOUBLE PRECISION | Correlated temperature reading |
| humidity_pct | DOUBLE PRECISION | Relative humidity, bounded 35–95% |
| door_open | BOOLEAN | Door state |
| battery_pct | DOUBLE PRECISION | Slowly declining battery charge |
| scenario | TEXT | Synthetic ground truth for evaluating behavior |

`ingested_at` is added by PostgreSQL. Each event field has its own matching column; events are not hidden in a JSON blob. Scenario labels are **not inputs to the anomaly model**.

## 3. Architecture and Kafka concepts

```mermaid
flowchart LR
    S[Stateful cold-chain generator] --> P[Python producer]
    P -->|key = sensor_id| K["Apache Kafka\ncoldchain.telemetry.v1\n3 partitions"]
    K --> R["Storage consumer\ngroup: coldchain-storage-v1"]
    K --> A["Analytics consumer\ngroup: coldchain-analytics-v1"]
    R --> E[(PostgreSQL sensor_events)]
    A --> D[(PostgreSQL sensor_analytics)]
    E --> U["Streamlit\nrefresh every 2 seconds"]
    D --> U
    U --> T["Caddy HTTPS proxy on Azure VM"]
```

- **Producer:** serializes each event as JSON, requires acknowledgements and enables Kafka producer idempotence. Failed deliveries stop the process rather than claiming success.
- **Topic:** `coldchain.telemetry.v1`, with three partitions, explicitly created by an initialization container.
- **Message key justification:** `sensor_id` keeps each sensor's readings in one Kafka partition, preserving the order needed for its rolling mean and sequential forecast.
- **Consumers:** storage writes `sensor_events`; analytics independently computes and writes `sensor_analytics`.
- **Consumer groups:** separate group IDs make both applications receive every reading. Instances within one group share partitions. Keep the topic's partition count unchanged during this demo; changing it can change key placement.
- **Persistence:** Kafka and PostgreSQL use named Docker volumes. Kafka retains messages for 24 hours. Single-broker replication factor 1 is appropriate for a teaching deployment, not a highly available production cluster.

## 4. Derived results and sequential-model extension

The analytics consumer computes and stores one result per event, independently of the dashboard:

1. The mean of the latest 20 readings for that sensor, including the current reading (a count-based window, approximately 40–60 seconds at the configured rate).
2. An alert when temperature leaves the demo range 2–8 °C.
3. A one-step temperature forecast and standardized prediction error from a causal exponentially weighted sequential model.

Let `x[t]` be temperature, `f[t]` the forecast made before processing it, and `e[t] = x[t] - f[t]`. With `alpha = 0.15`:

```text
f[t] = f[t-1] + alpha * e[t-1]
v[t] = (1-alpha) * v[t-1] + alpha * e[t-1]^2
score[t] = abs(x[t] - f[t]) / sqrt(max(v[t], 0.04))
```

First forecast equals the first observation, initial variance is 0.25, and the first 20 readings are warm-up. After warm-up, a score ≥3 produces a sequence anomaly. The current reading cannot influence its own forecast or scoring variance. State is loaded from committed analytics rows, so it survives consumer restarts. The model can alert to a sudden change before the absolute threshold is crossed; normal variability can also cause alerts. The dashboard plots saved actuals, rolling means, forecasts, and anomaly scores and shows timestamped alert reasons.

This is an online statistical sequential model; no claim is made that it is a trained neural network or Apache Flink. It is an interpretable optional extension beyond the base threshold rule. It can miss slow drift as the baseline adapts, is sensitive to the smoothing parameter, and has no guaranteed false-positive rate. Synthetic scenario labels provide controlled examples, not evidence of accuracy on real deployments. The 2–8 °C range is an illustrative policy, not food safety advice.

## 5. Delivery guarantees and failure behavior

Each database transaction commits **before** its Kafka offset is synchronously committed. A crash between these commits causes Kafka to replay the event. UUID primary keys and duplicate checks prevent duplicate raw or derived rows, and duplicates do not advance model state. This is at-least-once delivery with idempotent database writes, not a cross-system exactly-once transaction. A failed parse or database write stops the consumer without committing that event; Docker restarts it. A permanently invalid message therefore needs operator correction (there is no dead-letter queue).

Readings for one sensor are processed in Kafka partition order. The model uses processing order, not event-time watermarks, and assumes one producer for each sensor. No foreign key links the two tables because the independent consumers may write in either order. Streamlit shows a stale warning if the latest source event is more than ten seconds old. Database failure shows an error; the dashboard has no simulated fallback.

## 6. Verify and demonstrate

Run unit tests in the app image:

```bash
docker compose exec -T dashboard python -m unittest tests.test_pipeline -v
```

Run the real database replay test and Streamlit render test:

```bash
docker compose exec -T -e RUN_DB_TESTS=1 dashboard python -m unittest discover -s tests -v
```

The database test uses uniquely named test sensors and cleans up its rows. Run it before collecting evidence. Wait until the startup backlog drains and fresh events are arriving. Record more than five minutes:

```bash
mkdir -p evidence
docker compose exec -T dashboard python -m scripts.verify_live --seconds 310 > evidence/live-run.jsonl
tail -1 evidence/live-run.jsonl
```

The verifier fails if counts stop growing, either consumer becomes stale, recent p95 storage latency exceeds five seconds, sensors are missing, or no threshold/sequential alert has occurred. It records an initial baseline, then samples every ten seconds. A shorter run can be useful for debugging but does not prove the assignment duration. The dashboard adds up to two seconds of polling delay; database freshness is not a direct browser rendering latency measurement.

Show the Kafka topic and consumer groups:

```bash
docker compose exec -T kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --describe --topic coldchain.telemetry.v1
docker compose exec -T kafka /opt/kafka/bin/kafka-consumer-groups.sh --bootstrap-server kafka:9092 --all-groups --describe
```

Show matching database columns and growing row counts:

```bash
docker compose exec -T postgres psql -U coldchain -d coldchain -c '\d sensor_events'
docker compose exec -T postgres psql -U coldchain -d coldchain -c 'SELECT count(*) FROM sensor_events; SELECT count(*) FROM sensor_analytics;'
```

The submitted public dashboard runs on Azure; the optional Cloudflare profile remains available for temporary local previews. Follow [DEMO.md](DEMO.md) for the presentation and [DEPLOYMENT.md](DEPLOYMENT.md) for hosting details. Measured results and remaining submission steps are in [RESULTS.md](RESULTS.md).

## 7. Dashboard rubric checklist

| Criterion | Implementation and evidence |
|---|---|
| Source / producer (15) | Stateful non-orders source, ten fields, UUID/time/category/numbers; one-command startup; live-run evidence |
| Kafka (15) | Domain topic, three partitions, key rationale above, two named groups |
| Database (15) | Explicit event columns; persistent table; growing row counts |
| Stream processing (20) | Separate analytics consumer; persisted rolling mean, forecast, scores and alerts |
| Streamlit (20) | Automatic 2s refresh; four metrics; five charts; derived results plotted and alert table; public URL must remain reachable |
| Repository / README (5) | Runnable Compose setup, source story, architecture diagram, outcomes, ignored secrets and `.env.example` |
| Optional extension (up to 15) | Integrated causal sequential anomaly model with forecast/error charts, tests, interpretation and limitations |

The checklist maps implementation to the supplied rubric; grading remains the instructor's decision.

## 8. Operations and troubleshooting

- `docker compose logs --tail 50 SERVICE` shows errors. Use `producer`, `raw-consumer`, `analytics-consumer`, `kafka`, or `dashboard`.
- Port occupied: change `DASHBOARD_PORT` in `.env`; recreate dashboard. Leave internal Kafka and PostgreSQL ports unexposed.
- Waiting for analytics: inspect the analytics consumer and its group lag. Both consumers must run.
- To prove independence, stop the producer briefly: counts stop and the dashboard becomes stale. Start it again with `docker compose start producer`. Do this outside the uninterrupted five-minute evidence run.
- `docker compose stop` pauses the stack and preserves data. `docker compose up -d` resumes it.
- `docker compose down` removes containers/networks and preserves named data volumes. **Do not add `-v` unless you intend to erase the stored readings and broker history.**
- Credentials live in `.env`, which is excluded from both Git and the Docker build. `.env.example` contains placeholders. No external data API credentials are required.
- For a long-running server, add retention/archiving to PostgreSQL; these demo tables otherwise grow without bound. Do not expose database or broker ports publicly.

## References

- Course Kafka session: https://androidilicious.github.io/kafka-session/ (provided in assignment; unavailable from the development browser during implementation).
- [Apache Kafka official Docker quick start](https://kafka.apache.org/39/getting-started/quickstart/).
- [Streamlit automatic fragment reruns](https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment).
- [Streamlit Docker deployment](https://docs.streamlit.io/deploy/tutorials/docker).

For a reproducible synthetic model evaluation, run `python -m scripts.evaluate_model` from a Python environment with this project on its import path (the evaluation itself uses only the standard library). See RESULTS.md for incident detection and normal-label alert measurements. These are controlled simulation results, not a real-world accuracy claim.
