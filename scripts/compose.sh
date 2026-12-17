#!/usr/bin/env bash
set -eu
if docker compose version >/dev/null 2>&1; then
  exec docker compose "$@"
elif command -v docker-compose >/dev/null; then
  exec docker-compose "$@"
else
  echo "Install Docker with the Compose plugin and run make doctor." >&2
  exit 1
fi
