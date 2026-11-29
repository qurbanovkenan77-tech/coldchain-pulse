# Azure deployment

**[Open the public dashboard](https://coldchain-pulse-229205127.northcentralus.cloudapp.azure.com)**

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

The approved one-time systemd timer targets **January 1, 2027 at 00:00 America/New_York** (**05:00 UTC**), immediately after December 31. It invokes `deploy/stop_vm.py` on the Azure VM. **Verified: the timer is active, its next run is January 1 at 05:00 UTC, and the managed-identity dry run passed without requesting deallocation.** The VM's managed identity has a custom role with VM read, instance-status read and deallocate actions, assigned only to this VM. No saved password, client secret or developer laptop is needed.

The helper refuses deallocation before the configured UTC cutoff. It obtains a short-lived token from Azure Instance Metadata, requests VM deallocation and never logs the token. The timer persists across reboots, and the service retries a failed request. A VM that was off at the cutoff will attempt the overdue stop when next booted. Scheduling accuracy is approximately one minute, plus Azure deallocation time.

**The dashboard will be offline after the cutoff.** This stops VM compute consumption; retained disks and the public IP can still use credit. It does not delete the database. To eliminate all residual hosting costs after grading, deliberately retire the remaining resources after confirming that the repository and evidence are saved.

Inspect the timer on the server:

```bash
systemctl list-timers coldchain-cutoff.timer
systemctl status coldchain-cutoff.timer
python3 /usr/local/sbin/coldchain-stop-vm.py --dry-run
```

To extend the grading window, change both `/etc/systemd/system/coldchain-cutoff.timer` and `/etc/coldchain-cutoff.json` to the new approved UTC cutoff, then run `systemctl daemon-reload` and `systemctl restart coldchain-cutoff.timer`. If restarting the VM after the deadline for further work, first disable or update the cutoff through Azure Run Command so the overdue timer does not stop it again.
