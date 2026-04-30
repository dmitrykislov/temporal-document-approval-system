#!/usr/bin/env bash
#
# Build and run the entire Document Approval stack.
#
# Usage:
#   ./run.sh              # build + start (foreground logs)
#   ./run.sh -d           # build + start in background, then verify
#   ./run.sh down         # stop and remove containers
#   ./run.sh down -v      # stop and wipe volumes (Postgres + audit DB)
#   ./run.sh logs [svc]   # tail logs for one or all services
#   ./run.sh ps           # show container status
#   ./run.sh test         # run backend + frontend test suites against the running stack
#
set -euo pipefail

cd "$(dirname "$0")"

UI_PORT=8090
APP_PORT=3000
TEMPORAL_UI_PORT=8233

green()  { printf "\033[32m%s\033[0m\n" "$*"; }
yellow() { printf "\033[33m%s\033[0m\n" "$*"; }
red()    { printf "\033[31m%s\033[0m\n" "$*"; }

require_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    red "docker is not installed or not on PATH"; exit 1
  fi
  if ! docker compose version >/dev/null 2>&1; then
    red "docker compose v2 plugin is required"; exit 1
  fi
}

wait_for_health() {
  local url=$1 name=$2 attempts=${3:-60}
  yellow "Waiting for $name at $url ..."
  for i in $(seq 1 "$attempts"); do
    if curl -fsS "$url" >/dev/null 2>&1; then
      green "  $name is up"
      return 0
    fi
    sleep 1
  done
  red "  $name did not become ready within ${attempts}s"
  return 1
}

verify() {
  wait_for_health "http://localhost:${UI_PORT}/healthz" "FastAPI" 60
  wait_for_health "http://localhost:${APP_PORT}/" "React frontend" 30
  wait_for_health "http://localhost:${TEMPORAL_UI_PORT}/" "Temporal Web" 30
  green ""
  green "Stack is ready:"
  green "  App:           http://localhost:${APP_PORT}"
  green "  API docs:      http://localhost:${UI_PORT}/docs"
  green "  Temporal Web:  http://localhost:${TEMPORAL_UI_PORT}"
}

case "${1:-up}" in
  up)
    require_docker
    yellow "Building images and starting stack ..."
    if [[ "${2:-}" == "-d" || "${2:-}" == "--detach" ]]; then
      docker compose up -d --build
      verify
    else
      yellow "(Ctrl-C to stop; for detached mode: ./run.sh up -d)"
      docker compose up --build
    fi
    ;;
  down)
    require_docker
    shift
    docker compose down "$@"
    ;;
  logs)
    require_docker
    shift
    docker compose logs -f --tail=100 "$@"
    ;;
  ps)
    require_docker
    docker compose ps
    ;;
  verify)
    verify
    ;;
  test)
    require_docker
    if ! curl -fsS "http://localhost:${UI_PORT}/healthz" >/dev/null 2>&1; then
      red "Stack is not running. Start it first: ./run.sh up -d"
      exit 1
    fi
    yellow "=== Backend tests (live Temporal at localhost:7233) ==="
    if [[ -x .venv/bin/python ]]; then
      TEMPORAL_TARGET=localhost:7233 .venv/bin/python -m pytest tests/ -p no:cacheprovider -q
    else
      red "No .venv detected. Run: uv sync --extra dev"
      exit 1
    fi
    yellow "=== Frontend tests ==="
    (
      cd frontend
      if [[ ! -d node_modules ]]; then
        yellow "Installing frontend deps ..."
        npm install --no-audit --no-fund
      fi
      ./node_modules/.bin/vitest run --reporter=basic
    )
    green "All test suites passed."
    ;;
  -h|--help|help)
    grep -E '^#( |$)' "$0" | sed 's/^# \{0,1\}//'
    ;;
  *)
    red "Unknown command: $1"
    echo "Run './run.sh help' for usage."
    exit 2
    ;;
esac
