# Public dashboard, with free and persistent options

**Current submission URL:** https://coldchain-pulse-229205127.northcentralus.cloudapp.azure.com

The primary deployment is the Azure for Students VM described below. The laptop tunnel section is an optional preview method and is no longer the submission deployment.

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

## Azure for Students deployment

The Azure configuration adds a Caddy reverse proxy with automatic HTTPS, persisted certificates, and container log rotation. The server runs the same Kafka/consumer/PostgreSQL/Streamlit pipeline as the local demo.

- Subscription: **Azure for Students**, with its spending limit verified **On** before creation. Do not upgrade to Pay-As-You-Go or remove the spending limit if you want the credit cutoff to remain in effect.
- VM: Ubuntu 24.04, `Standard_B2als_v2` (2 vCPUs, 4 GiB RAM), 64 GiB Standard SSD OS disk, in an allowed student region.
- Public ingress: HTTP/HTTPS only. Database, Kafka, and SSH are not exposed. Administrative commands can use Azure VM Run Command after university sign-in.
- Compute retail rate checked at deployment: **$0.0376/hour**, approximately **$0.90/day**, excluding disk, public-IP and any other applicable charges. This uses the student credit; it is not an indefinitely free VM. See the Azure portal for actual billed usage and remaining credit.
- When the protected student credit is exhausted, Azure disables the subscription. The dashboard then becomes unavailable. Back up data before expiry.

On the VM, `/opt/coldchain` holds the checkout and ignored `.env`. The initial boot invokes `scripts/azure-bootstrap.sh` with the Azure public hostname. For subsequent operations:

```bash
cd /opt/coldchain
docker compose -f docker-compose.yml -f docker-compose.azure.yml ps
docker compose -f docker-compose.yml -f docker-compose.azure.yml logs --tail 50
docker compose exec -T dashboard python -m scripts.verify_live --seconds 310
```

The VM and containers restart automatically after a reboot. An Azure deallocation stops compute charges while the VM is off, but retained disks/public-IP resources can still consume credit. Deleting the dedicated resource group removes the hosted deployment and its stored data; do that only when you intend to retire the assignment.

### Administrative access after university sign-in

Use normal browser sign-in with `az login`; the university may block device-code login. Keep every management command scoped to the student subscription. For example:

```bash
az vm run-command invoke \
  --subscription 'Azure for Students' \
  --resource-group coldchain-pulse-student \
  --name coldchain-vm \
  --command-id RunShellScript \
  --scripts 'cd /opt/coldchain && docker compose -f docker-compose.yml -f docker-compose.azure.yml ps'
```

To pause the cloud VM intentionally (the dashboard will go offline):

```bash
az vm deallocate --subscription 'Azure for Students' --resource-group coldchain-pulse-student --name coldchain-vm
```

To resume it:

```bash
az vm start --subscription 'Azure for Students' --resource-group coldchain-pulse-student --name coldchain-vm
```

The public IP uses a Standard allocation and the DNS hostname is attached to that resource. Retain those resources if you want the same hostname. Server startup can take a few minutes before all containers and HTTPS are ready.


### Approved end-of-December cutoff

The approved one-time systemd timer targets **January 1, 2027 at 00:00 America/New_York** (**05:00 UTC**), immediately after December 31. It invokes `deploy/stop_vm.py` on the Azure VM. **Verified: the timer is active, its next run is January 1 at 05:00 UTC, and the managed-identity dry run passed without requesting deallocation.** The VM's managed identity has a custom role with VM read, instance-status read and deallocate actions, assigned only to this VM. No saved password, client secret or developer laptop is needed. Azure Automation account creation was unavailable in the intersection of the student's permitted regions; no Automation account or runbook is used.

The helper refuses deallocation before the configured UTC cutoff. It obtains a short-lived token from Azure Instance Metadata, requests VM deallocation and never logs the token. The timer persists across reboots, and the service retries a failed request. A VM that was off at the cutoff will attempt the overdue stop when next booted. Scheduling accuracy is approximately one minute, plus Azure deallocation time.

**The dashboard will be offline after the cutoff.** This stops VM compute consumption; retained disks and the public IP can still use credit. It does not delete the database. To eliminate all residual hosting costs after grading, deliberately retire the remaining resources after confirming that the repository and evidence are saved.

Inspect the timer on the server:

```bash
systemctl list-timers coldchain-cutoff.timer
systemctl status coldchain-cutoff.timer
python3 /usr/local/sbin/coldchain-stop-vm.py --dry-run
```

To extend the grading window, change both `/etc/systemd/system/coldchain-cutoff.timer` and `/etc/coldchain-cutoff.json` to the new approved UTC cutoff, then run `systemctl daemon-reload` and `systemctl restart coldchain-cutoff.timer`. If restarting the VM after the deadline for further work, first disable or update the cutoff through Azure Run Command so the overdue timer does not stop it again.
