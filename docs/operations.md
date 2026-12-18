# Operations

Python 3.11+, Linux. Install `pip install .` in a venv. Run `fixswap auto --once` for diagnosis; `fixswap auto --reserve 20 --reclaim-pid PID` for dry-run. Use `fixswap uri proc://fixswap/process/identity --args '{"pid":1234}'` with a real PID. Never enable apply on production before VM validation.

Validation: `make local`; `docker compose run --rm tests`; `docker compose run --rm uri-integration`; `make pressure`; `make vm` (requires guest image). Docker and QEMU were unavailable for this release. The URI integration test was skipped because uribus is absent. No kernel writes were performed.

If identity changes, reclaim refuses the operation and auto disables further reclaim attempts for that session when the handler error is propagated as an exception. Verify error propagation in real URI Bus before enabling apply.
