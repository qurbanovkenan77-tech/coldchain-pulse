#!/usr/bin/env bash
# Run on a fresh Ubuntu 24.04 VM as root: bash azure-bootstrap.sh DNS_NAME
set -euo pipefail
public_hostname=${1:?Pass the Azure public DNS hostname}
if [[ ! "$public_hostname" =~ ^[a-z0-9][a-z0-9.-]+\.cloudapp\.azure\.com$ ]]; then
  echo 'Expected an Azure public DNS hostname' >&2
  exit 1
fi
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y docker.io docker-compose-v2 git openssl
install -d -m 755 /etc/docker
printf '%s\n' '{"log-driver":"json-file","log-opts":{"max-size":"10m","max-file":"3"}}' > /etc/docker/daemon.json
systemctl enable --now docker
install -d -m 755 /opt/coldchain
if [[ ! -d /opt/coldchain/.git ]]; then
  git clone https://github.com/qurbanovkenan77-tech/coldchain-pulse.git /opt/coldchain
fi
cd /opt/coldchain
if [[ ! -f .env ]]; then
  umask 077
  printf 'POSTGRES_PASSWORD=%s\nDASHBOARD_BIND_ADDRESS=127.0.0.1\nDASHBOARD_PORT=8501\nPUBLIC_HOSTNAME=%s\n' "$(openssl rand -hex 24)" "$public_hostname" > .env
fi
docker compose -f docker-compose.yml -f docker-compose.azure.yml up -d --build
printf 'Dashboard: https://%s\n' "$public_hostname"
