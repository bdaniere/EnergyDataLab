#!/bin/bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
infra_dir="$(cd -- "$script_dir/../infra" && pwd)"
env_file="$infra_dir/.env"

if [[ ! -f "$env_file" ]]; then
    echo "Error: $env_file is missing. Copy infra/.env.example to infra/.env and configure it." >&2
    exit 1
fi

exec docker compose --env-file "$env_file" -f "$infra_dir/docker-compose.yml" "$@"
