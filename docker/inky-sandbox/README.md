# Inky sandbox image for `make verify`

Extends the existing sandbox image (python:3.11-slim + git/gh) with what
`make verify` needs to build,
run and click through the app **without internet**: Node 22, headless Chromium
(Playwright), the backend's Python packages in a venv, PostgreSQL 15, make, curl.

## 1. Build (on a machine with internet)

From the repo root, on the `upgrade-2026` branch (or whichever branch has the
dependency files you want baked in):

```bash
docker build -f docker/inky-sandbox/Dockerfile -t inky-sandbox:verify .
```

Hosts the build downloads from (allow these in squid for the build machine):

| Host | Used for |
|---|---|
| `registry-1.docker.io`, `auth.docker.io`, `production.cloudflare.docker.com` | base images `python:3.11-slim`, `node:22-bookworm-slim` |
| `deb.debian.org` | apt: git, gh, postgresql, make, Chromium's system libraries |
| `pypi.org`, `files.pythonhosted.org` | pip: yfinance etc. and `backend/requirements.txt` |
| `registry.npmjs.org` | npm: `frontend/` and `e2e/` packages |
| `cdn.playwright.dev`, `playwright.download.prss.microsoft.com` | the Chromium build Playwright uses (with `playwright.azureedge.net` as an older fallback) |

None of these are needed at run time: the finished image works offline.

Moving it to Inky's host if that host is offline:

```bash
docker save inky-sandbox:verify | gzip > inky-sandbox-verify.tar.gz
# copy across, then on Inky's host:
docker load < inky-sandbox-verify.tar.gz
```

## 2. Point Hermes at it

In `~/.hermes/config.yaml` on Inky's host (keep the git/gh settings from the
earlier GitHub setup guide):

```yaml
terminal:
  backend: docker
  docker_image: inky-sandbox:verify
  docker_forward_env:
    - GH_TOKEN
```

Restart Hermes so the container is recreated. Do the same for the tester bot's
Hermes if it runs separately.

Notes:

- Chromium in Docker wants more shared memory than the default 64 MB. If
  screenshots come out blank or the browser crashes, add
  `docker_extra_args: ["--shm-size=1g"]` (or `--ipc=host`).
- The image sets `VERIFY_OFFLINE=1` and `VERIFY_PREBUILT_DEPS=/opt/epi-deps`,
  so `make verify` uses the baked dependencies and never calls a registry.

## 3. Check it from inside the sandbox

```bash
node -v && python3 --version && psql --version && git --version && gh --version
cd <repo> && make verify
```

The first run copies `node_modules` in (a few seconds). Results are in
`artifacts/summary.md` and `artifacts/screenshots/`.

## When dependencies change

If someone adds a package to `frontend/package.json`, `e2e/package.json` or
`backend/requirements.txt`, the baked copy no longer matches and
`make verify` stops at "Install ... deps" with an offline install error.
That is the signal to rebuild the image (step 1). Inky should report it rather
than work around it.
