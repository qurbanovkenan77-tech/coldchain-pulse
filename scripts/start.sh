#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
if [ ! -f .env ]; then
  umask 077
  printf 'POSTGRES_PASSWORD=%s\nDASHBOARD_PORT=8501\n' "$(openssl rand -hex 24)" > .env
fi
docker compose up -d --build
printf '\nDashboard: http://localhost:8501\nCheck startup: docker compose ps\n'
