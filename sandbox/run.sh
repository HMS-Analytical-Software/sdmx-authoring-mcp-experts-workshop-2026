#!/bin/sh
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
REPO_DIR=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd)
COMPOSE="docker compose -f $SCRIPT_DIR/compose.yml"
PROJECT_NAME=${FMR_SANDBOX_PROJECT_NAME:-sdmx-authoring-fmr}
FMR_PORT_EXPLICIT=${FMR_PORT:+1}
FMR_PORT=${FMR_PORT:-5000}
FMR_TEST_USER=${FMR_TEST_USER:-demo}
FMR_TEST_PASSWORD=${FMR_TEST_PASSWORD:-password}
TIMEOUT=${FMR_HEALTH_TIMEOUT:-300}

compose() {
  FMR_PORT=$FMR_PORT \
  FMR_TEST_USER=$FMR_TEST_USER \
  FMR_TEST_PASSWORD=$FMR_TEST_PASSWORD \
  FMR_SERVER_URL=${FMR_SERVER_URL:-http://localhost:$FMR_PORT} \
    $COMPOSE -p "$PROJECT_NAME" "$@"
}

health() {
  deadline=$(( $(date +%s) + TIMEOUT ))
  while [ "$(date +%s)" -lt "$deadline" ]; do
    if curl --fail --silent --max-time 3 \
      "http://localhost:$FMR_PORT/ws/fusion/info/product" >/dev/null 2>&1 \
      && curl --fail --silent --max-time 3 \
      "http://localhost:$FMR_PORT/sdmx/v2/structure/agencyscheme/SDMX/AGENCIES/1.0" \
      | grep -q 'BIS'; then
      echo "FMR is ready at http://localhost:$FMR_PORT"
      return 0
    fi
    if ! compose ps --format json 2>/dev/null | grep -q 'fmr'; then
      echo "FMR sandbox is not running; use '$0 up' first" >&2
      return 1
    fi
    sleep 2
  done

  echo "FMR did not become ready within ${TIMEOUT}s" >&2
  compose logs --no-color >&2 || true
  return 1
}

up() {
  compose up -d --build
  health
}

case "${1:-help}" in
  up)
    up
    ;;
  health)
    health
    ;;
  reset)
    compose down --volumes --remove-orphans
    up
    ;;
  down)
    compose down --remove-orphans
    ;;
  logs)
    shift
    compose logs "$@"
    ;;
  test)
    shift
    if [ -z "${FMR_SANDBOX_PROJECT_NAME:-}" ]; then
      PROJECT_NAME="sdmx-authoring-fmr-test-$$-$(date +%s)"
    fi
    if [ -z "${FMR_PORT_EXPLICIT:-}" ]; then
      FMR_PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1]); s.close()')
    fi
    cleanup() {
      compose down --volumes --remove-orphans >/dev/null 2>&1 || true
    }
    trap cleanup EXIT HUP INT TERM
    compose down --volumes --remove-orphans >/dev/null 2>&1 || true
    up
    status=0
    (
      cd "$REPO_DIR"
      FMR_REQUIRED=1 \
      BASE_HOST=localhost \
      FMR_PORT=$FMR_PORT \
      FMR_TEST_USER=$FMR_TEST_USER \
      FMR_TEST_PASSWORD=$FMR_TEST_PASSWORD \
        uv run pytest "$@"
    ) || status=$?
    if [ "$status" -ne 0 ]; then
      echo "Tests failed; collecting FMR sandbox logs" >&2
      compose logs --no-color >&2 || true
    fi
    exit "$status"
    ;;
  help|-h|--help)
    cat <<'EOF'
Usage: sandbox/run.sh COMMAND [ARGS]

Commands:
  up             Build and start the FMR sandbox, retaining existing state.
  health         Wait until the FMR API is ready.
  test [args]    Reset, start, run pytest with required FMR, then clean up.
  logs [args]    Show Compose logs; extra arguments are passed to `docker compose logs`.
  reset          Remove sandbox state, rebuild, start, and wait for readiness.
  down           Stop containers while retaining data volumes.

Examples:
  ./sandbox/run.sh test tests/test_agencies.py -v
  ./sandbox/run.sh test -q
  ./sandbox/run.sh logs -f fmr fmrbootstrap
EOF
    ;;
  *)
    echo "Unknown sandbox command: $1" >&2
    exec "$0" help
    ;;
esac
