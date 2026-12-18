# Local workload API integration (0.9.20)
`fixswap uri proc://fixswap/workload/services` queries Ollama on loopback port 11434 and Docker through /var/run/docker.sock. No proxy or remote endpoint is used. Responses are limited to 2 MiB and 20 items; timeout is 2 seconds per socket operation. Docker access requires existing socket permission; do not grant it solely for this feature (Docker access can be root-equivalent).

`fixswap uri proc://fixswap/ollama/unload --args '{"model":"example"}'` is a plan only. The handler can execute with an explicitly apply-enabled Python Session and confirm=true. It does not establish whether requests are active: never automate this operation without workload coordination. No Docker mutations are implemented. The auto controller does not invoke this handler. The web console permits workload/services as a read-only URI.

## Anomalies
- INT-001: API unavailable or malformed response: return unavailable; no change.
- INT-002: model remains loaded after request: report still_loaded; no automatic retry.
These are documented conditions, not new auto detector codes.

## Verification
Mock API tests only; real Ollama, Docker, URI Bus and upstream WellManifest validation pending. Existing URI Bus audit is used; no new JSONL event schema introduced.
