# Instructions for coding agents (Inky)

This repo is the `upgrade-2026` rewrite of Epidigitalogy: FastAPI + PostgreSQL
backend in `backend/`, React (Create React App, TypeScript) frontend in
`frontend/`. Work on a branch off `upgrade-2026`, never on `master`.

## The verify loop: you may not commit until it passes

You cannot see a screen and Dave should not have to look for you. Before every
commit, prove the change works:

1. Run `make verify`. It installs deps, starts a throwaway Postgres with test
   data, runs backend and frontend tests, builds the frontend, starts the app,
   and drives it in headless Chromium.
2. Read `artifacts/summary.md`. For every failing step, read its log in
   `artifacts/logs/`. For UI failures also read `artifacts/console/*.txt`
   (browser console errors, page errors, failed API calls) and the Playwright
   output in `artifacts/logs/playwright.log`.
3. **Look at every screenshot** in `artifacts/screenshots/` (open the PNGs as
   images). Check each (manual) item in `ACCEPTANCE.md` against them. A passing
   test run with a broken-looking screen is not a pass.
4. Fix the cause, then go back to step 1. For quick UI-only iterations with the
   servers still running elsewhere you can use `make verify-ui`, but the final
   run before committing must be a full `make verify`.

### Rules

- **Commit only when** `make verify` exits 0 **and** you have checked every
  ACCEPTANCE.md item against the screenshots and can say why each one holds.
- **Attempt cap: 5.** One attempt = one full `make verify` run after a fix. If it
  still fails after 5 attempts, stop. Do not keep going and do not commit.
  Push nothing; report to Dave (format below).
- Never make a check pass by weakening it: don't edit `ACCEPTANCE.md`, delete or
  skip tests, loosen assertions in `e2e/` or `backend/tests/`, or change
  `e2e/fixtures/seed.sql` to dodge a failure. If you think a check is wrong,
  say so in your report and let Dave decide.
- If verify fails at "Install ... deps" in the offline sandbox, the sandbox
  image is out of date (dependencies changed). Stop and tell Dave to rebuild it
  (`docker/inky-sandbox/README.md`). Don't try to fetch packages another way.
- Keep runs inside your Docker sandbox. Never run the app, installs or tests on
  Dave's desktop.

## When it passes: push a draft PR

```bash
git checkout -b <short-topic-branch>     # if not already on one
git add -A && git commit -m "<what changed and why>"
git push -u origin HEAD
gh pr create --draft --base upgrade-2026 --title "<title>" --body-file artifacts/summary.md
```

Then add a PR comment listing each ACCEPTANCE.md item with one line on what
you saw in the screenshot. Dave reads the diff and your notes on GitHub; CI
runs `make verify` again on the PR and uploads the screenshots as a
downloadable artifact.

## When you stop without a pass: report

Send Dave:

1. What you were trying to do.
2. The `artifacts/summary.md` table from the last run.
3. The first error from the first failing step, verbatim.
4. What you tried in each of your attempts and why it didn't work.
5. What you think is needed (a decision, a dependency, a sandbox rebuild...).

## Handy facts

- Ports: backend 8000, frontend 3000 (`frontend/package.json` proxies `/api` to 8000).
- Demo login: `admin` / `admin`.
- Test data: `e2e/fixtures/seed.sql`; expected numbers in `e2e/tests/expected.ts`.
- UI checks: `e2e/tests/acceptance.spec.ts` (test titles start with the ACCEPTANCE ID).
- New screen or feature? Add an ACCEPTANCE item draft in your report and a matching
  Playwright test that saves a screenshot with `shot(page, '<ID>', '<name>')`.
