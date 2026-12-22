# Sandbox image for Inky (and the tester bot): Dave's existing sandbox image
# plus everything `make verify` needs, baked in at build time so the sandbox
# itself needs NO internet.
#
# Build from the REPO ROOT (it reads the dependency files), on a machine with internet:
#
#   docker build -f docker/inky-sandbox/Dockerfile -t inky-sandbox:verify .
#
# Rebuild whenever backend/requirements.txt, frontend/package*.json or
# e2e/package*.json change. `make verify` stops at "Install ... deps" when the
# baked deps no longer match (offline install fails); that's the signal.

# Node 22 comes from the official image (copied in below).
FROM node:22-bookworm-slim AS node

# ---- Dave's existing sandbox (unchanged) ------------------------------------
# Python 3.11 is fine: the backend's pinned deps (pydantic 2.5, psycopg2 2.9.9)
# have no wheels for 3.13+, so don't bump this past 3.12.
FROM python:3.11-slim
RUN pip install --no-cache-dir yfinance pdfplumber openpyxl
RUN apt-get update \
 && apt-get install -y --no-install-recommends git gh ca-certificates \
 && rm -rf /var/lib/apt/lists/*

# ---- Additions for `make verify` --------------------------------------------
ENV DEBIAN_FRONTEND=noninteractive \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    VERIFY_PREBUILT_DEPS=/opt/epi-deps \
    VERIFY_OFFLINE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NPM_CONFIG_UPDATE_NOTIFIER=false \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_AUDIT=false

# Node 22 + npm/npx. Copy only node's own files: copying all of /usr/local
# would overwrite this image's Python.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
 && node -v && npm -v

# PostgreSQL (scratch DB per verify run), make, curl, pkill/runuser, and the
# headers psycopg2 / bcrypt may need if a wheel is missing.
# The postgresql package creates the "postgres" user; verify.sh runs the
# scratch server as that user when the sandbox runs as root.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      postgresql postgresql-client make curl procps util-linux \
      build-essential libpq-dev \
 && rm -rf /var/lib/apt/lists/*

# ---- Prebuilt app dependencies (matched by hash in scripts/verify.sh) -------
WORKDIR /opt/epi-deps

COPY backend/requirements.txt backend/requirements.txt
RUN python3 -m venv venv \
 && venv/bin/pip install --no-cache-dir -r backend/requirements.txt \
 && cat backend/requirements.txt | sha256sum | cut -c1-16 > backend-requirements.hash

COPY frontend/package.json frontend/package-lock.json frontend/
RUN cd frontend && npm ci \
 && cat package.json package-lock.json | sha256sum | cut -c1-16 > package.hash

COPY e2e/package.json e2e/package-lock.json e2e/
RUN cd e2e && npm ci \
 && cat package.json package-lock.json | sha256sum | cut -c1-16 > package.hash

# Chromium matching the pinned @playwright/test version. Kept as separate
# steps so a failure says which part broke:
#   install-deps = apt packages Chromium needs (needs Debian/Ubuntu apt mirrors)
#   install      = the browser download (needs cdn.playwright.dev / playwright.download.prss.microsoft.com)
RUN cd e2e && npx playwright install-deps chromium && rm -rf /var/lib/apt/lists/*
RUN cd e2e && npx playwright install chromium
RUN chmod -R a+rX /opt/epi-deps /ms-playwright

# Build-time check that headless Chromium actually launches in this image.
RUN cd /opt/epi-deps/e2e && node -e "require('@playwright/test').chromium.launch().then(b => b.close()).then(() => console.log('chromium ok'))"

WORKDIR /workspace
