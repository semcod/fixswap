# Local configurator
Run `fixswap serve` as an ordinary user. The OS assigns a free port by binding port 0 on 127.0.0.1; the browser opens automatically. Use `--no-open` for headless operation or `--port 8765` for a fixed port. Ctrl+C stops the server. The URL contains a random session token. The read-only endpoint calls setup/recommend through URI Bus; errors are displayed rather than silently bypassing the bus. Downloaded JSON is a proposed policy, not an applied configuration. Host RAM availability is distinguished from the cgroup limit. No kernel writes, remote bind, or shell execution are exposed. HTTP tests use an injected fake bus; real upstream integration remains unverified.

## Live monitoring (0.9.3)
The browser polls `api/observe` every five seconds after each response, routed through `proc://fixswap/memory/observe`. The chart retains 60 samples in browser memory only. `api/top` routes to `proc://fixswap/swap/top` and returns up to 20 processes ranked by VmSwap; refresh is manual after initial load. VmSwap excludes some shared memory. Host metrics are not cgroup-local. Missing PSI yields HTTP 503; no synthetic values are substituted. Both routes are token-protected, loopback-only and read-only. No privileged operations are exposed. Browser rendering and actual URI Bus runtime remain unverified.

## 0.9.4: Operator simulation
Start/Stop controls a server-owned worker, not a privileged host daemon. Every five seconds the worker reads memory/observe and policy/decide through URI Bus. The last 120 events and counts are available via GET api/auto. POST api/auto/start accepts reserve and profile; POST api/auto/stop accepts an empty object. Both require the exact loopback Origin and session token. No apply option is accepted. Stop is cooperative; a blocked upstream call can delay it. Events are in-memory only, not a durable event store. Real URI Bus and browser tests remain pending.

## 0.9.5 – konsola
POST api/console accepts mode (nl/dsl/uri) and text (max 512 characters).
Read-only queries use URI Bus. Mutating DSL intents return a plan with apply=false.
Explicit URI commands are rejected unless on the read-only allowlist.
Same-origin and session-token checks apply. No shell execution.

## Autotune (0.9.15)
The Autotune panel combines the current operator session's observational ranking, hardware policy, current observation, decision and adaptive reclaim plan through URI Bus. GET api/autotune requires profile and reserve (5–80); optional pid (2–4194304) is a hypothetical candidate only. No reclaim or configuration handler is called. Exported policy is the hardware baseline, not an automatically validated optimum. No historical before/after comparison is implemented here. Start Auto simulation to collect windows; without sufficient data no trial candidate is recommended.
