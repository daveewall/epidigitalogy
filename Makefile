# One command for the whole build -> test -> look-at-the-UI loop.
# See AGENTS.md for how Inky uses it and ACCEPTANCE.md for what "done" means.

.PHONY: verify verify-ui deps clean help

help:
	@echo "make verify     build, test, launch the app, run Playwright UI checks (artifacts/ gets screenshots + logs)"
	@echo "make verify-ui  same, but reuse already-running servers on :8000 and :3000 (fast UI-only loop)"
	@echo "make deps       install backend, frontend and e2e dependencies only"
	@echo "make clean      remove artifacts/ and the scratch database"

verify:
	@bash scripts/verify.sh

verify-ui:
	@VERIFY_UI_ONLY=1 bash scripts/verify.sh

deps:
	@VERIFY_DEPS_ONLY=1 bash scripts/verify.sh

clean:
	rm -rf artifacts .verify
