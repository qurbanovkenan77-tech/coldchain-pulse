# Validation results

The application runs with a real Apache Kafka 3.9.1 broker, PostgreSQL 16.6, and Python 3.12 containers. All six source/model, real-database replay, and Streamlit rendering tests passed. See [test output](evidence/tests.txt), [topic configuration](evidence/topic.txt), and [consumer group offsets](evidence/consumer-groups.txt).

A final uninterrupted 310-second observation is being collected in `evidence/verified-live-run.jsonl`. Measured totals will be inserted after it completes. An earlier startup/reconfiguration observation failed freshness, monotonic-count, and latency checks, so it is not used as successful evidence. Startup backlog can take longer than steady-state events to arrive.

## Sequential-model evaluation

`python -m scripts.evaluate_model` replays 9,600 generated events over ten cycles with seed 77. The model receives temperatures and its own previous state; scenario labels are used only for evaluation. The [machine-readable results](evidence/model-evaluation.json) show:

- 20 simulated incidents; all 20 produced a sequential alert during the incident.
- Median detection delay: zero batches (the first incident reading).
- 16 incidents reached both alert types; the sequence alert preceded the absolute threshold in all 16.
- One sequence alert among 9,060 normal-labelled readings after warm-up (approximately 0.011%). Normal labels include post-incident recovery.

These results demonstrate the concept on one designed, seeded simulation. They do not establish generalization, a calibrated real-world false-positive rate, or performance on gradual faults. The model can adapt to sustained drift, and other seeds, noise levels or sensor sampling rates can change these outcomes.

## Public availability

The public Cloudflare URL was opened in a browser and displayed actual database readings, charts and alerts without a sign-in. It is free temporary demo hosting: the laptop, Docker and tunnel must stay running. A university VM is a possible persistent alternative, but access and eligibility have not been confirmed. The supplied assignment does not name or promise a university hosting service.

Before submission, test the public URL from your phone on mobile data and arrange availability throughout grading. A successful temporary demo is not proof of always-on hosting.
