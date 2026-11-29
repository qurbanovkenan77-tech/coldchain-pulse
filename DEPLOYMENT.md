# Public dashboard, with free and persistent options

## Free demo link from your laptop

The optional tunnel profile publishes **only Streamlit**. Kafka and PostgreSQL stay on Docker's internal network. No Cloudflare account, domain or data API key is required.

```bash
docker compose --profile share up -d tunnel
docker compose logs tunnel
```

Find the `https://...trycloudflare.com` URL in the logs. Open it on your phone with mobile data and confirm the charts update. Put that exact URL at the top of README.md and submit it alongside the GitHub repository URL.

Keep your laptop awake and plugged in, Docker running, and this tunnel container running. On macOS, `caffeinate -is` in a terminal can prevent idle sleep while the command remains active; keep the lid open. A restarted tunnel gets a new hostname: update the README and the submission if it changes. `docker compose stop tunnel` makes the link unavailable.

**This is temporary demo hosting, not an always-on deployment.** Cloudflare provides no Quick Tunnel uptime guarantee. If your instructor may open the URL days later while your laptop is off, this option cannot satisfy that availability requirement. Confirm the grading window or use a persistent server. The free link is useful for demonstrations, not a promise of permanent availability.

Reference: [Cloudflare Quick Tunnels](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

## Persistent server (university VM or an existing cloud VM)

A university Linux VM is a possible no-cost persistent option if your school provides one. You need permission to run Docker, sufficient RAM/disk, and an inbound web port. If none is available, a cloud account may require payment or eligibility for credits; no paid resources are created by this repository.

1. Obtain an Ubuntu server with roughly 4 GB available RAM and adequate disk. Install Docker Engine and its Compose plugin using [Docker's official Ubuntu instructions](https://docs.docker.com/engine/install/ubuntu/).
2. Clone this repository, enter its directory and run `bash scripts/start.sh` as an account authorized to use Docker.
3. Allow public TCP 8501 in the provider's firewall/security group. Keep 9092 and 5432 closed. The dashboard is read-only and all displayed telemetry is synthetic.
4. Open `http://YOUR_SERVER_PUBLIC_IP:8501` from outside the server's network. For a durable HTTPS URL, attach a domain and configure a reverse proxy such as Caddy or your institution's proxy with WebSocket support. Streamlit uses WebSockets.
5. Replace the top README link with the verified public URL. Run the five-minute verifier on that server as well. Keep the server running throughout grading.

[Streamlit's Docker deployment guide](https://docs.streamlit.io/deploy/tutorials/docker) documents container hosting and network accessibility.

## Why not put the whole pipeline in Streamlit Community Cloud?

The repository needs a continuously running Kafka broker, PostgreSQL, producer and two consumers. A hosted Streamlit frontend alone does not start this Compose stack. Community Cloud can be a frontend if a separate server hosts the continuously running backend and a securely reachable database, but that creates another deployment dependency. Never replace Kafka with dashboard-generated data to make a hosting demo appear complete.

GitHub Codespaces can provide limited included compute time for a demo, but codespaces stop on inactivity and have usage quotas. It is not presented here as always-on hosting. See [GitHub's included usage](https://docs.github.com/en/billing/concepts/product-billing/github-codespaces).
