# Validation results

The application runs with a real Apache Kafka 3.9.1 broker, PostgreSQL 16.6, and Python 3.12 containers. All six source/model, real-database replay, and Streamlit rendering tests passed. See [test output](evidence/tests.txt), [topic configuration](evidence/topic.txt), and [consumer group offsets](evidence/consumer-groups.txt).

The final **310-second unattended observation passed every check**. Raw rows grew from **1,112 to 2,344**, and derived rows grew from **1,112 to 2,344**. Eight sensors remained present; both streams stayed fresh at every ten-second sample. The largest recorded one-minute p95 database ingestion latency was **0.019 seconds**. At the end, the stored history contained **62 threshold-alert readings** and **10 sequence-anomaly readings**. Alert counts refer to readings, not distinct incidents. The dashboard's two-second refresh adds polling delay beyond storage latency.

See the complete [observation log](evidence/verified-live-run.jsonl). This is a local live-stack measurement, not the GitHub Actions run. The GitHub workflow independently builds and tests the stack; its status is visible in the repository's Actions tab. An earlier startup/reconfiguration observation failed freshness, monotonic-count, and latency checks, so it is not used as successful evidence. Startup backlog can take longer than steady-state events to arrive.

## Sequential-model evaluation

`python -m scripts.evaluate_model` replays 9,600 generated events over ten cycles with seed 77. The model receives temperatures and its own previous state; scenario labels are used only for evaluation. The [machine-readable results](evidence/model-evaluation.json) show:

- 20 simulated incidents; all 20 produced a sequential alert during the incident.
- Median detection delay: zero batches (the first incident reading).
- 16 incidents reached both alert types; the sequence alert preceded the absolute threshold in all 16.
- One sequence alert among 9,060 normal-labelled readings after warm-up (approximately 0.011%). Normal labels include post-incident recovery.

These results demonstrate the concept on one designed, seeded simulation. They do not establish generalization, a calibrated real-world false-positive rate, or performance on gradual faults. The model can adapt to sustained drift, and other seeds, noise levels or sensor sampling rates can change these outcomes.

## Public availability

The primary dashboard now runs on an Azure for Students VM at https://coldchain-pulse-229205127.northcentralus.cloudapp.azure.com with a valid HTTPS certificate. A browser showed actual database readings, charts and alerts without sign-in. Kafka, PostgreSQL, the source and both consumers also run on that VM. The laptop containers were stopped and the Azure endpoint continued responding.

The cloud deployment independently passed all six application/integration tests and a 310-second unattended stream observation. See the Azure evidence files below for measured results. GitHub's independent end-to-end workflow also completed successfully.

Student credit is consumed while the VM runs. The Azure spending limit was verified **On** before deployment and again after deployment. The dashboard stops being available if the VM is deallocated or credit is exhausted. The earlier Cloudflare tunnel was only a local preview and has been retired; use the Azure URL for submission.

### Azure live-run evidence

The Azure observer recorded **310 seconds**, with raw rows growing from **56 to 1,288** and derived rows growing from **56 to 1,288**. The largest sampled recent p95 database ingestion latency was **0.230 seconds**. All freshness, growth, sensor-presence and alert checks passed.

- [Azure observation log](evidence/azure-live-run.jsonl)
- [Azure application/integration tests](evidence/azure-tests.txt)
- [Azure consumer group offsets](evidence/azure-consumer-groups.txt)

### Automatic cutoff verification

The VM's systemd timer is enabled and active, with its next run confirmed as **2027-01-01 05:00 UTC**, equivalent to **January 1 at midnight in New York**, immediately after December 31. A live managed-identity dry run passed without invoking deallocation. A separate guard test confirmed that an early deallocation attempt is refused before network access. No destructive shutdown was performed during testing. [Verification summary](evidence/cutoff-summary.json).

The identity has read/status/deallocate permissions scoped only to the assignment VM. Deallocation stops VM compute consumption; the retained disk and public IP can continue consuming credit.
