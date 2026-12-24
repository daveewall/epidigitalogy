#!/usr/bin/env bash
# make verify: build, test, launch the app and check the UI with headless Chromium.
#
# Everything it produces goes to artifacts/:
#   artifacts/summary.md          pass/fail per step + acceptance results (read this first)
#   artifacts/screenshots/*.png   full-page screenshot of every screen checked
#   artifacts/console/*.txt       browser console errors, page errors, failed requests per screen
#   artifacts/logs/*.log          output of every step (backend server, frontend server, tests...)
#   artifacts/playwright-report/  HTML report with traces for failed checks
#
# Exit code 0 only when every step passed.
#
# Knobs (environment variables):
#   DATABASE_URL        use this Postgres instead of a throwaway one (it will be migrated + seeded!)
#   VERIFY_UI_ONLY=1    skip install/tests/build and reuse servers already running on :8000/:3000
#   VERIFY_DEPS_ONLY=1  only install dependencies
#   VERIFY_OFFLINE=1    never hit a package registry; fail if dependencies are missing
#   PYTHON              interpreter for backend/.venv (default python3; pinned deps need <= 3.12)
#   VERIFY_PREBUILT_DEPS  dir with deps baked into the sandbox image (see docker/inky-sandbox)
#   PG_BIN              directory holding initdb/pg_ctl (auto-detected)
#   CHROMIUM_PATH       browser binary for Playwright if its own Chromium isn't installed

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

ART="$ROOT/artifacts"
STATE="$ROOT/.verify"
API_PORT=8000          # frontend/package.json "proxy" points here
WEB_PORT=3000
PG_PORT="${PG_PORT:-55432}"

rm -rf "$ART"
mkdir -p "$ART/logs" "$ART/screenshots" "$ART/console" "$STATE"

SUMMARY="$ART/summary.md"
FAILED=0
PIDS=()
PG_STARTED=0

{
  echo "# make verify"
  echo
  echo "- When: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  echo "- Commit: $(git rev-parse --short HEAD 2>/dev/null || echo '?')$(git diff --quiet 2>/dev/null || echo ' (+ uncommitted changes)')"
  echo "- Branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
  echo
  echo "| Step | Result | Log |"
  echo "|---|---|---|"
} > "$SUMMARY"

c_red=$'\033[31m'; c_grn=$'\033[32m'; c_ylw=$'\033[33m'; c_off=$'\033[0m'
[ -t 1 ] || { c_red=; c_grn=; c_ylw=; c_off=; }

# run_step <name> <logfile-basename> <command...>
run_step() {
  local name="$1" log="$ART/logs/$2.log"; shift 2
  printf '%s ... ' "$name"
  local start=$SECONDS
  if "$@" >"$log" 2>&1; then
    printf '%sPASS%s (%ss)\n' "$c_grn" "$c_off" $((SECONDS - start))
    echo "| $name | PASS | logs/$(basename "$log") |" >> "$SUMMARY"
    return 0
  else
    printf '%sFAIL%s (%ss) - see %s\n' "$c_red" "$c_off" $((SECONDS - start)) "${log#$ROOT/}"
    echo "| $name | **FAIL** | logs/$(basename "$log") |" >> "$SUMMARY"
    tail -n 25 "$log" | sed 's/^/    /'
    FAILED=1
    return 1
  fi
}

skip_step() {
  printf '%s ... %sSKIP%s (%s)\n' "$1" "$c_ylw" "$c_off" "$2"
  echo "| $1 | SKIP | $2 |" >> "$SUMMARY"
}

cleanup() {
  # Servers run in their own process group (setsid), so this also stops the
  # children CRA's dev server forks. Only processes this script started.
  for pid in "${PIDS[@]:-}"; do
    [ -n "$pid" ] && kill -TERM -- "-$pid" 2>/dev/null
  done
  if [ "$PG_STARTED" = 1 ]; then
    pg_as "$PG_BIN/pg_ctl" -D "$PGDATA_DIR/data" -m fast stop >/dev/null 2>&1 || true
    cp "$PGDATA_DIR/server.log" "$ART/logs/postgres-server.log" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

wait_for_url() { # url seconds [pid-that-must-stay-alive]
  local url="$1" secs="$2" pid="${3:-}"
  for _ in $(seq 1 "$secs"); do
    curl -fsS -o /dev/null "$url" 2>/dev/null && return 0
    if [ -n "$pid" ] && ! kill -0 "$pid" 2>/dev/null; then echo "server process exited early"; return 1; fi
    sleep 1
  done
  return 1
}

hash_of() { cat "$@" 2>/dev/null | sha256sum | cut -c1-16; }

# ---------------------------------------------------------------- dependencies

# VERIFY_PREBUILT_DEPS: a directory baked into the sandbox image
# (docker/inky-sandbox/Dockerfile) holding a venv and node_modules built from
# this repo's dependency files. Used when the files still match, so an offline
# sandbox needs no registry. If they no longer match, normal install is tried.
PREBUILT="${VERIFY_PREBUILT_DEPS:-}"
PY="$ROOT/backend/.venv/bin/python"

install_backend() {
  if [ -n "$PREBUILT" ] && [ -x "$PREBUILT/venv/bin/python" ] \
     && [ "$(cat "$PREBUILT/backend-requirements.hash" 2>/dev/null)" = "$(hash_of backend/requirements.txt)" ]; then
    PY="$PREBUILT/venv/bin/python"
    echo "using prebuilt venv $PREBUILT/venv"; return 0
  fi
  local stamp="$STATE/backend-deps.$(hash_of backend/requirements.txt)"
  [ -x "$PY" ] && [ -f "$stamp" ] && { echo "backend deps up to date"; return 0; }
  [ -x "$PY" ] || "${PYTHON:-python3}" -m venv backend/.venv || return 1
  if [ "${VERIFY_OFFLINE:-0}" = 1 ]; then
    "$PY" -m pip install --no-index ${PIP_FIND_LINKS:+--find-links "$PIP_FIND_LINKS"} -r backend/requirements.txt || return 1
  else
    "$PY" -m pip install -q -r backend/requirements.txt || return 1
  fi
  rm -f "$STATE"/backend-deps.*; touch "$stamp"
}

npm_install() { # dir
  local dir="$1" name; name="$(basename "$1")"
  local stamp="$STATE/$name-deps.$(hash_of "$dir/package.json" "$dir/package-lock.json")"
  [ -d "$dir/node_modules" ] && [ -f "$stamp" ] && { echo "$name deps up to date"; return 0; }
  if [ -n "$PREBUILT" ] && [ -d "$PREBUILT/$name/node_modules" ] \
     && [ "$(cat "$PREBUILT/$name/package.hash" 2>/dev/null)" = "$(hash_of "$dir/package.json" "$dir/package-lock.json")" ]; then
    echo "copying prebuilt $name/node_modules from $PREBUILT"
    rm -rf "$dir/node_modules" && cp -a "$PREBUILT/$name/node_modules" "$dir/node_modules" || return 1
    rm -f "$STATE/$name"-deps.*; touch "$stamp"; return 0
  fi
  local flags=(--no-audit --no-fund)
  [ "${VERIFY_OFFLINE:-0}" = 1 ] && flags+=(--offline)
  if [ -f "$dir/package-lock.json" ]; then
    (cd "$dir" && npm ci "${flags[@]}") || return 1
  else
    (cd "$dir" && npm install "${flags[@]}") || return 1
  fi
  rm -f "$STATE/$name"-deps.*; touch "$stamp"
}

# ---------------------------------------------------------------- database

find_pg_bin() {
  [ -n "${PG_BIN:-}" ] && return 0
  if command -v initdb >/dev/null 2>&1; then PG_BIN="$(dirname "$(command -v initdb)")"; return 0; fi
  PG_BIN="$(ls -d /usr/lib/postgresql/*/bin 2>/dev/null | sort -V | tail -n1)"
  [ -n "$PG_BIN" ] && [ -x "$PG_BIN/initdb" ]
}

# Postgres refuses to run as root (Docker sandboxes usually are root), so in
# that case the scratch server runs as the "postgres" user from a dir it owns.
pg_as() {
  if [ "$(id -u)" = 0 ]; then runuser -u postgres -- "$@"; else "$@"; fi
}

start_scratch_db() {
  find_pg_bin || { echo "No DATABASE_URL and no initdb found (install postgresql or set DATABASE_URL)"; return 1; }
  PGDATA_DIR="${TMPDIR:-/tmp}/epidigitalogy-verify-pg"
  rm -rf "$PGDATA_DIR"; mkdir -p "$PGDATA_DIR"
  if [ "$(id -u)" = 0 ]; then
    id postgres >/dev/null 2>&1 || { echo "running as root and no 'postgres' user to run Postgres as"; return 1; }
    chown postgres "$PGDATA_DIR"
  fi
  pg_as "$PG_BIN/initdb" -D "$PGDATA_DIR/data" -U verify --auth=trust >/dev/null || return 1
  pg_as "$PG_BIN/pg_ctl" -D "$PGDATA_DIR/data" -l "$PGDATA_DIR/server.log" \
      -o "-p $PG_PORT -k $PGDATA_DIR -c listen_addresses=127.0.0.1" -w start || { cat "$PGDATA_DIR/server.log"; return 1; }
  PG_STARTED=1
  "$PG_BIN/createdb" -h 127.0.0.1 -p "$PG_PORT" -U verify epidigitalogy_verify || return 1
  export DATABASE_URL="postgresql://verify@127.0.0.1:$PG_PORT/epidigitalogy_verify"
  echo "scratch database: $DATABASE_URL"
}

migrate_and_seed() {
  local f
  for f in backend/migrations/*.sql; do
    echo "== $f"
    psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f "$f" || return 1
  done
  echo "== e2e/fixtures/seed.sql"
  psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -q -f e2e/fixtures/seed.sql || return 1
}

# ---------------------------------------------------------------- servers

start_backend() {
  (cd backend && DATABASE_URL="$DATABASE_URL" exec setsid "$PY" -m uvicorn app.main:app \
      --host 127.0.0.1 --port "$API_PORT") >"$ART/logs/backend-server.log" 2>&1 &
  PIDS+=($!)
  wait_for_url "http://127.0.0.1:$API_PORT/health" 60 "${PIDS[-1]}" \
    || { echo "backend did not answer /health in 60s:"; cat "$ART/logs/backend-server.log"; return 1; }
  echo "backend up on :$API_PORT"
}

start_frontend() {
  # DANGEROUSLY_DISABLE_HOST_CHECK: CRA 5 + a "proxy" setting otherwise dies with
  # "options.allowedHosts[0] should be a non-empty string". Local-only server.
  (cd frontend && BROWSER=none PORT="$WEB_PORT" HOST=127.0.0.1 DANGEROUSLY_DISABLE_HOST_CHECK=true CI=true \
      exec setsid npx react-scripts start) \
      >"$ART/logs/frontend-server.log" 2>&1 &
  PIDS+=($!)
  wait_for_url "http://127.0.0.1:$WEB_PORT/" 180 "${PIDS[-1]}" \
    || { echo "frontend dev server did not come up in 180s:"; cat "$ART/logs/frontend-server.log"; return 1; }
  echo "frontend up on :$WEB_PORT"
}

# ---------------------------------------------------------------- main

if [ "${VERIFY_UI_ONLY:-0}" != 1 ]; then
  run_step "Install backend deps"  deps-backend  install_backend         || { echo; echo "Cannot continue without backend deps."; exit 1; }
  run_step "Install frontend deps" deps-frontend npm_install frontend    || { echo; echo "Cannot continue without frontend deps."; exit 1; }
  run_step "Install e2e deps"      deps-e2e      npm_install e2e         || { echo; echo "Cannot continue without e2e deps."; exit 1; }
  [ "${VERIFY_DEPS_ONLY:-0}" = 1 ] && exit 0

  if [ -z "${DATABASE_URL:-}" ]; then
    run_step "Start scratch Postgres" postgres start_scratch_db || exit 1
  fi
  run_step "Migrate + seed database" migrate migrate_and_seed || exit 1

  run_step "Backend tests (pytest)" backend-tests \
    bash -c "cd backend && DATABASE_URL='$DATABASE_URL' '$PY' -m pytest -q --junitxml='$ART/backend-junit.xml'"
  run_step "Frontend unit tests" frontend-tests \
    bash -c "cd frontend && CI=true npx react-scripts test --watchAll=false --passWithNoTests"
  # The CRA build also type-checks src/ (a TS error fails it).
  run_step "Frontend build + type check" frontend-build \
    bash -c "cd frontend && CI=false npx react-scripts build"

  run_step "Start backend server"  backend-start  start_backend  || BACKEND_DOWN=1
  run_step "Start frontend server" frontend-start start_frontend || FRONTEND_DOWN=1
else
  skip_step "Install / tests / build" "VERIFY_UI_ONLY=1"
  wait_for_url "http://127.0.0.1:$API_PORT/health" 5 || { echo "VERIFY_UI_ONLY: nothing on :$API_PORT"; exit 1; }
  wait_for_url "http://127.0.0.1:$WEB_PORT/" 5        || { echo "VERIFY_UI_ONLY: nothing on :$WEB_PORT"; exit 1; }
fi

if [ "${BACKEND_DOWN:-0}" = 1 ] || [ "${FRONTEND_DOWN:-0}" = 1 ]; then
  skip_step "UI checks (Playwright)" "app did not start"
else
  run_step "UI checks (Playwright)" playwright \
    bash -c "cd e2e && ARTIFACTS_DIR='$ART' BASE_URL='http://127.0.0.1:$WEB_PORT' API_URL='http://127.0.0.1:$API_PORT' npx playwright test"
fi

# Acceptance table written by the Playwright reporter (e2e/acceptance-reporter.ts)
if [ -f "$ART/acceptance.md" ]; then
  { echo; cat "$ART/acceptance.md"; } >> "$SUMMARY"
fi

{
  echo
  if [ "$FAILED" = 0 ]; then
    echo "**Result: PASS.** Now look at every screenshot in artifacts/screenshots/ against ACCEPTANCE.md before committing."
  else
    echo "**Result: FAIL.** Fix the first failing step, then run \`make verify\` again."
  fi
} >> "$SUMMARY"

echo
echo "Summary: ${SUMMARY#$ROOT/}"
if [ "$FAILED" = 0 ]; then
  echo "${c_grn}make verify: PASS${c_off}"
else
  echo "${c_red}make verify: FAIL${c_off}"
fi
exit "$FAILED"
