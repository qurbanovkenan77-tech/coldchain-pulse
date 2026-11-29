# Five-minute demo and explanation

Before presenting, open the public URL on your phone using mobile data (not your laptop's Wi-Fi). It must work without a GitHub or Cloudflare sign-in. Keep the laptop on power, awake, with Docker and the tunnel running. Do not restart the tunnel after submitting its URL.

1. **0:00 — Story and architecture.** “I monitor refrigerated cargo across two depots. My synthetic sensors preserve temperature state and simulate door openings and compressor faults.” Show the README architecture diagram.
2. **0:30 — Producer and Kafka.** Show `docker compose ps` and producer logs. Explain the topic, key and two independent consumer groups. “Sensor ID is the key so each sensor's sequential readings stay ordered in one partition.”
3. **1:15 — Database.** Show the schema and row counts using the README commands. Run counts again later. Explain explicit event columns and UUID deduplication. “Offsets commit after database transactions, so replay is safe.”
4. **2:00 — Dashboard.** Point to all four metrics and the temperature, per-sensor and humidity charts. Let the numbers change without touching Reload. Point to freshness and the database query timestamp.
5. **3:00 — Derived results.** Inspect CC-06. Explain its persisted rolling mean and forecast. Show the score threshold and alert table. Failure cycles repeat automatically; if a fault has recovered, show its earlier spike in history.
6. **4:00 — Sequential extension.** “The forecast uses previous readings only. It scores the new reading before adapting, warms up for 20 readings, and stores state in PostgreSQL. It can detect a sudden rise before 8 °C, but can miss gradual drift and can raise false positives.” Ground-truth scenario labels do not enter the detector.
7. **5:10 — Evidence and submission.** Show the verifier's PASS and 310-second duration in RESULTS.md. Open the repository and public dashboard links. Explain free tunnel availability honestly.

## Questions you should be able to answer

- **Why two groups?** Both applications need the complete stream. Sharing one group would split events between storage and analytics.
- **Why Kafka rather than direct database inserts?** It separates producer and consumers, preserves partition order, and lets a stopped consumer catch up from retained messages.
- **Where does processing happen?** In `pipeline/consumer.py` and `pipeline/model.py`, persisted in `sensor_analytics`; Streamlit only reads results.
- **What happens on a crash?** Replays are deduplicated by event ID; saved model state survives restarts. Retention and a single broker impose limits.
- **Is the data real?** No. The generator is synthetic and stateful; the transport, database and dashboard are real running services.
- **Does the URL stay online forever?** No. The free tunnel depends on the laptop and its process. A persistent server is needed for durable unattended access.

## Submission gate

- [ ] Your own explanation is ready and you understand each component.
- [ ] GitHub repository opens and contains source, Compose, README, diagram and `.env.example`.
- [ ] Public dashboard opens on mobile data without login.
- [ ] Stream changes visibly and has four metrics, five charts, and derived alerts.
- [ ] Five-minute evidence passes; retain a short screen recording if your instructor accepts supporting evidence.
- [ ] README's first link is the same dashboard URL you submit.
- [ ] The dashboard stays online throughout the expected grading window.
