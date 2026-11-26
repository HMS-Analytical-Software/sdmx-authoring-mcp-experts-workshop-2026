#!/bin/sh
set -eu

BASE_URL="http://fmr:8179"
ROOT_USER="${ROOT_USER}"
ROOT_PASSWORD="${ROOT_PASSWORD}"
MAX_RETRIES="${MAX_RETRIES:-90}"
CONNECT_TIMEOUT="${CURL_CONNECT_TIMEOUT:-2}"

json_escape() {
  if printf '%s' "$1" | grep -q '[[:cntrl:]]'; then
    echo "FMR credentials must not contain control characters" >&2
    exit 1
  fi
  printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'
}

ROOT_USER_JSON=$(json_escape "$ROOT_USER")
ROOT_PASSWORD_JSON=$(json_escape "$ROOT_PASSWORD")

ready() {
  curl --fail --silent \
    --connect-timeout "$CONNECT_TIMEOUT" \
    --max-time 5 \
    "$BASE_URL/$1" >/dev/null 2>&1
}

echo "Waiting for the FMR installer..."
attempt=1
retry_delay=1
until ready "install.html?step=2"; do
  if [ "$attempt" -ge "$MAX_RETRIES" ]; then
    echo "FMR installer did not become ready" >&2
    exit 1
  fi
  sleep "$retry_delay"
  retry_delay=$((retry_delay + 1))
  [ "$retry_delay" -gt 10 ] && retry_delay=10
  attempt=$((attempt + 1))
done

COOKIE_HEADER="$({
  curl --fail --silent -D - -o /dev/null "$BASE_URL/install.html?step=2"
} | awk 'BEGIN { IGNORECASE = 1 } /^Set-Cookie:/ {
  if (match($0, /JSESSIONID=[^;]+/)) {
    print substr($0, RSTART, RLENGTH)
    exit
  }
}')"

if [ -z "$COOKIE_HEADER" ]; then
  echo "Could not obtain an FMR installation session" >&2
  exit 1
fi

curl --fail --silent -X POST -H "Cookie: $COOKIE_HEADER" \
  "$BASE_URL/ws/secure/settings/saveLicenceAgreement"

curl --fail --silent -X POST \
  -H "Cookie: $COOKIE_HEADER" \
  -H "Content-Type: application/json" \
  --data 'Fusion Metadata Registry' \
  "$BASE_URL/ws/secure/settings/saveRegistryName"

curl --fail --silent -X POST \
  -H "Cookie: $COOKIE_HEADER" \
  -H "Content-Type: application/json" \
  --data "{\"username\":\"$ROOT_USER_JSON\",\"password\":\"$ROOT_PASSWORD_JSON\",\"maxLoginAttempts\":\"-1\"}" \
  "$BASE_URL/ws/secure/settings/saveRootSecuritySettings"

echo "Completing FMR installation..."
curl --fail --silent -X POST \
  -u "$ROOT_USER:$ROOT_PASSWORD" \
  -H "Content-Type: text/plain" \
  --data "/opt/backup" \
  "$BASE_URL/ws/secure/settings/restoreFromBackup"

curl --fail --silent -X POST \
  -H "Cookie: $COOKIE_HEADER" \
  -H "Content-Type: application/json" \
  "$BASE_URL/ws/secure/settings/completeInstall"

attempt=1
until ready "ws/fusion/info/product"; do
  if [ "$attempt" -ge "$MAX_RETRIES" ]; then
    echo "FMR did not become ready after installation" >&2
    exit 1
  fi
  sleep 2
  attempt=$((attempt + 1))
done

attempt=1
until curl --fail --silent \
  "$BASE_URL/sdmx/v2/structure/agencyscheme/SDMX/AGENCIES/1.0" | grep -q BIS; do
  if [ "$attempt" -ge "$MAX_RETRIES" ]; then
    echo "FMR seed data did not become queryable" >&2
    exit 1
  fi
  sleep 2
  attempt=$((attempt + 1))
done

touch /opt/fmr-state/bootstrap-complete
echo "FMR bootstrap complete."
