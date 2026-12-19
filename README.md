# fixswap 0.1.0

## AI Cost Tracking

![PyPI](https://img.shields.io/badge/pypi-costs-blue) ![Version](https://img.shields.io/badge/version-0.9.83-blue) ![Python](https://img.shields.io/badge/python-3.9+-blue) ![License](https://img.shields.io/badge/license-Apache--2.0-green)
![AI Cost](https://img.shields.io/badge/AI%20Cost-$0.36-orange) ![Human Time](https://img.shields.io/badge/Human%20Time-5.6h-blue) ![Model](https://img.shields.io/badge/Model-openrouter%2Fqwen%2Fqwen3--coder--next-lightgrey)

- 🤖 **LLM usage:** $0.3619 (22 commits)
- 👤 **Human dev:** ~$560 (5.6h @ $100/h, 30min dedup)

Generated on 2026-12-19 using [openrouter/qwen/qwen3-coder-next](https://openrouter.ai/qwen/qwen3-coder-next)

---

Linux only. Install: `python3 -m pip install .` (prefer a virtual environment).

`fixswap status`, `fixswap top`, `fixswap optimize` and `fixswap daemon` are read-only by default. `sudo /absolute/path/to/fixswap daemon --apply --reserve 20` changes global vm.swappiness to 1 above 25% MemAvailable and 60 below 20%, with hysteresis. Ctrl-C restores the starting value. SIGTERM or crashes may leave the last setting active. Record the original value using status; restore explicitly with `sudo /absolute/path/to/fixswap restore --original VALUE --apply`.

This is a preference, not a hard threshold. Existing swapped pages are not actively migrated; Linux faults them back when accessed. No swapoff, process termination or cache dropping is performed. MemAvailable includes reclaimable memory. Tested policy only; root/kernel integration not tested. No external runtime dependencies.

## NL / DSL (0.2.0)

```sh
fixswap nl 'Zostaw 30% wolnego RAM' --plan
fixswap nl 'Co zajmuje swap?'
fixswap dsl 'swap.optimize reserve=20'
sudo fixswap dsl 'swap.watch reserve=20 interval=2' --apply
fixswap schema > openapi.json
```

NL uses a deterministic Polish/English phrase grammar. Unknown phrases fail closed.
The OpenAPI file is a local operation contract for API matching (e.g. semcod/apifit), not a running HTTP server. No direct apifit runtime integration has been verified. No active swap page migration is implemented. `--apply` is never inferred from NL.

## Lab 0.3.0

`make local` runs unit tests and synthetic trace; `make test`, `make simulate`, `make pressure` run Compose services. Pressure test can be OOM-killed if host swap is unavailable; this is a valid outcome, not proof of optimization. It allocates 144 MiB with a 128 MiB cgroup RAM limit. No host sysctls are changed. Results are in results/. Do not run pressure tests on an already overloaded host.

VM: supply your own bootable Debian/Ubuntu qcow2 with SSH, Python 3, pip/setuptools, and at least 2 GiB guest swap; no image is bundled. `make vm` starts a disposable snapshot using QEMU TCG (slow). SSH to localhost:2222 using your guest credentials. Inside guest mount the project (`sudo mkdir -p /mnt/project; sudo mount -t 9p -o trans=virtio,version=9p2000.L project /mnt/project`), then run `sudo env PYTHONPATH=/mnt/project/src python3 /mnt/project/lab/guest_benchmark.py --confirm-disposable-vm --mode adaptive --reserve 20`. Repeat on fresh guest snapshots with fixed1, fixed10, fixed60 and adaptive. Record stdout on host via SSH redirection. Guest benchmark changes only guest swappiness and restores it on normal exit; snapshot discards changes on shutdown. Workload may not create pressure on every guest. Compare deltas of pswpin/pswpout, PSI totals and workload exit code. For zRAM comparisons configure it in separate guest images and repeat; not automated yet. No active swap-in is implemented. OpenAPI remains a local operation contract, not an HTTP server or verified apifit runtime integration.

## 0.4.0: experimental bounded prefetch
`fixswap top` then `fixswap nl "Odzyskaj RAM procesu 123"` (dry run).
`sudo .venv/bin/fixswap dsl "swap.reclaim pid=123 reserve=20 batch=16 limit=256" --apply`.
Requires Linux pidfd, process_madvise libc symbol, PSI and kernel permissions.
Only explicit PID, writable private mappings with reported swap. Mapping addresses can change; advice may include resident pages and is not guaranteed to fetch swapped pages. Budget is advisory and races with other allocations. PSI full avg10 >=5 stops work. No swapoff, no killing. Default cap 256 MiB of advised virtual addresses, not measured swap recovery. Run in disposable VM first. Docker tests are unprivileged; do not grant host privileges. Existing VM benchmark remains unchanged and does not benchmark reclaim automatically.

## Local WellManifest adoption (0.5.0)
`fixswap policy-check policies/memory.json` validates the local contract.
`fixswap optimize --policy-file policies/memory.json --event-log events.jsonl` is a dry run.
`fixswap report events.jsonl` projects events without executing commands.
The policy file currently governs optimize/daemon, not reclaim. The upstream packs are not pinned or installed; `.wellmanifest/adoption.json` records pending verification. No upstream conformance is claimed.

## Reactive auto (0.6.0)

`fixswap auto --once` prints a read-only decision. `fixswap auto --reserve 20 --interval 5` monitors continuously. `sudo .venv/bin/fixswap auto --apply` changes only swappiness and restores on normal exit. `fixswap dsl 'swap.auto reserve=20 interval=5'` and `fixswap nl 'Automatycznie optymalizuj pamięć'` use the same controller. See docs/anomalies.md. Never use apply inside a shared-kernel container.

## 0.7.0 Feedback
`fixswap feedback events.jsonl` produces an observational ranking and transition report. `fixswap auto --event-log events.jsonl` emits feedback events and pauses tuning after observed deterioration. Rankings are not used to automatically select settings; workloads may differ. No active reclaim is enabled by auto. Existing WellManifest adoption remains local and unverified upstream.

## 0.8.0 URI Bus (optional)
Install `pip install '.[uri]'`. `fixswap uri proc://fixswap/memory/status` calls the actual SDK in read-only/dry-run mode. `fixswap auto --uri-state .fixswap-uribus` routes observation, decisions and configuration through the SDK; add `--apply` only on a trusted host. Existing JSONL remains separate. No automatic reclaim, no remote authorization, no cross-process exactly-once guarantee. Rollback remains local. The upstream SDK was not installed in the build environment; handler unit tests are not SDK integration tests.

## 0.8.1 — URI Bus required for auto
`fixswap auto` now opens a real URI Bus session by default. Observation, decision,
configuration, feedback and restoration use URI handlers. No fallback is intended.
Set `--uri-state` to a trusted writable directory (root-owned for privileged use).
`docker compose run --rm uri-integration` checks the real dependency round trip.
Automatic page-in is still disabled. Legacy CLI paths are not migrated yet.

## 0.8.2 experimental reactive reclaim
`fixswap auto --reclaim-pid 1234` plans a bounded reclaim through `policy/react` and `swap/reclaim` on URI Bus. Add `--apply` only in an isolated VM after validating the PID. One 4 MiB address range budget per 60 seconds; first listed PID only. PID reuse is not prevented across cycles: do not use unattended on a production host. No automatic process discovery. Advice is not guaranteed swap-in. Errors disable further reclaim in this session. Existing dry-run default remains. Upstream URI runtime and real kernel tests remain required.

## 0.8.3
Process identity guard via URI Bus. See [documentation index](docs/README.md), [logs](logs/README.md), [release report](reports/README.md). 39 tests passed, one skipped. Upstream WellManifest and real URI Bus integration remain unverified.

## Hardware-aware setup (0.9.0)
See [setup](docs/setup.md). `fixswap setup --profile ai --policy-out policies/local.json` or `fixswap nl "Dobierz ustawienia swap"`. `fixswap auto --hardware --profile ai` selects a hardware-specific policy through URI Bus. Setup is read-only except optional new policy/log files. No automatic swap creation or resizing.

## Matrix
See [multi-OS lab](docs/matrix.md). Run `make matrix`.

## Browser configurator

`fixswap serve` opens a local browser on an automatically assigned port. See [documentation](docs/serve.md).

### Live dashboard (0.9.3)
`fixswap serve` opens the configurator and live RAM/SWAP/PSI chart, with a manual refresh of the top 20 swapped processes. See `docs/serve.md`. No kernel changes are exposed by the web UI.

### Operator simulation (0.9.4)
Run `fixswap serve`, select a profile and reserve, and click Start in Auto – symulacja. Stop requests cooperative cancellation. No kernel changes are performed. The last 120 events are visible in the panel. See docs/serve.md.

## Web console
Run `fixswap serve` and select NL, DSL or URI. Queries use URI Bus; changes return plans only.

Diagnostics: see [docs/diagnostics.md](docs/diagnostics.md).

Benchmark: `fixswap benchmark events.jsonl` or the Benchmark panel in `fixswap serve`. See [benchmark documentation](docs/benchmark.md).

## System service (experimental)
See [docs/service.md](docs/service.md) for installation, permissions and rollback.

See [durable recovery](docs/recovery.md). Recovery runs on the next apply-mode auto startup, not automatically at boot.

Hardware probe: `fixswap probe` or `make probe`; see docs/hardware-probe.md.

Native codec probe: see docs/native-codecs.md.

## Kernel matrix
See [docs/kernel-matrix.md](docs/kernel-matrix.md).

Web Autotune: see docs/serve.md.

### Workload inventory
`fixswap uri proc://fixswap/workload/inventory` or `fixswap serve` → Obciążenia AI i kontenery.

Process discovery: `fixswap auto --discover` (read-only ranking). See docs/process-ranking.md.

## 0.9.20
Local Ollama/Docker API diagnostics and explicitly confirmed Ollama unload handler; see [integrations](docs/integrations.md).

See [policy deployment](docs/deployment.md) for versioned configuration.

Adaptive polling: `fixswap auto --adaptive` (see docs/cadence.md).

### Event-driven monitoring
`fixswap auto --adaptive --event-driven` (dry run by default). See docs/pressure-events.md.

See [resource budget](docs/resource-budget.md) for `auto --resource-budget`.

Experimental active recovery: see [docs/page-recovery.md](docs/page-recovery.md).

### Terminal dashboard (0.9.26)
`fixswap pages --pid PID` displays measured RAM and swap on interactive stderr, with JSON on stdout. `--no-ui` disables it. For continuous monitoring use `fixswap auto --adaptive --event-driven > events.jsonl`; stdout is redirected to prevent interleaved JSON from corrupting the dashboard. The displayed swap delta is system-wide, not attributable to fixswap. No active recovery backend changes in this release.

Experimental backend: `fixswap pages --pid PID --backend process-vm-readv` (dry run). See [limitations](docs/remote-read.md).

Guest benchmark: see [docs/page-benchmark.md](docs/page-benchmark.md).

### Comparative guest benchmark (0.9.29)
Inside a disposable VM with active swap: `sudo env PYTHONPATH=src python3 lab/compare_pages.py --confirm-disposable-vm > reports/page-comparison.json`. Three fresh trials per backend, alternating order. Recommendation only, never automatic activation. CPU includes child workload; PSI is guest-wide. Net VmSwap throughput includes setup and verification. No confirmed result means exit 2.

### Terminal dashboard
Run `fixswap tui --reserve 20` in a TTY. R plans only, B changes backend, +/- changes planned rate, P pauses, Q quits. Requires URI Bus. Global swap delta is not proof of recovery.

### 0.9.31
TUI ranking and dry-run planning run in a single background worker. Rate changes affect subsequent plans only. Q waits for the current request before closing. No active migration is enabled.

### Experimental TUI execution (0.9.32)
`fixswap tui --enable-apply` enables A after a successful R plan for the same selected identity, rate and backend. Each authorization is single-use and capped at 4 MiB. Default TUI remains read-only. Q waits for the current operation; P pauses display only. Test only on disposable processes. Observed residency and net VmSwap change are separate metrics.

### 0.9.33: batched page recovery
`fixswap pages --backend process-vm-readv` groups up to 32 pages per call.
Safety checks occur before each batch (up to 128 KiB on 4 KiB pages).
Partial reads stop the operation. Reports include `batch_pages` and `read_calls`.
The existing rate and total limits remain unchanged. Live swap benchmark required.

### Bounded recovery campaign (experimental)

`fixswap recover-loop --pid PID --total-mib 256 --batch-mib 16` previews one batch. Add `--apply --expected-identity JSON` only for an explicitly authorized test process. Each batch routes through URI Bus; stops on reserve + 5 percentage points, backend stop, or no observed progress. The total is a requested scan budget, not a guaranteed recovered amount. Dashboard updates between batches. No automatic multi-process migration.

### Adaptive recovery
`recover-loop --adaptive-rate --rate-mib 4 --max-rate-mib 16` adjusts requested rate between batches in apply mode. Existing safety checks remain active.

### Automatic recovery resume (0.9.36)
Add `--adaptive-rate --auto-resume --max-wait-seconds 120` to an authorized `recover-loop` invocation. Recovery waits on pressure/reserve stops, checks identity and fresh PSI every two seconds, and requires three safe observations (RAM above reserve + 7 percentage points, memory/io full below 1%, CPU some below 25%). The cumulative sleep budget is bounded; invalid PSI, identity changes, read errors and ordinary no-progress results do not resume. Interrupted batches count against the requested session budget. This is not a hard wall-clock timeout for kernel calls. Dry-run never waits. Terminal WAIT status uses measured memory, not simulated progress.

### Multi-process recovery (0.9.37)
`fixswap recover-multi --identities "$IDENTITIES_JSON" --total-mib 256` ranks only explicitly authorized process identities (JSON array of identity objects from `process/identity`). Dry-run by default; `--apply` is experimental and intended for isolated test processes. Shared requested budget, sequential campaigns, stop on pressure or unexpected errors. Ranking is a snapshot of the top 100 processes, not a continuous global scan. No automatic resume in multi mode yet.

### Dynamic recovery (0.9.38)
`fixswap recover-multi --identities "$(cat identities.json)" --until-reserve --total-mib 256 --reserve 20` refreshes the ranking between batches. Add `--apply` only for authorized test processes. The session stops at reserve + 5 percentage points, exhausted candidates, pressure or budget. No-progress candidates are excluded for the session. The budget remains mandatory in effect (default 256 MiB). Observed bytes are cumulative batch observations, not unique pages. Automatic resume is not enabled in this mode.

### 0.9.39: unified recovery entry points
`fixswap auto --recover-swap --identities "$(cat identities.json)" --total-mib 256 --reserve 20` runs the bounded multi-process recovery mode (dry-run by default). This is separate from the sysctl auto controller; do not combine its flags with the legacy auto flags. Add `--apply` only for explicitly authorized test processes. In `fixswap tui --enable-apply --campaign-mib 16`, R prepares a plan and C authorizes a bounded campaign for that selected identity; A retains the 4 MiB operation. Q waits for the worker; P pauses display only. No live campaign cancellation yet.

### Activity-aware recovery
Dynamic recovery (`--until-reserve`) ranks authorized candidates using major fault and CPU tick deltas between batches. Missing metrics fall back to swap size. Major faults are not necessarily swap faults. No new permissions are granted.

### Recovery profiling (0.9.41)
`pages` reports `timing_seconds` for safety, recheck, read, verify and throttle. These are completed stage timings, not a full accounting of elapsed time. Adjacent pagemap entries are read together.

### 0.9.42: simpler recovery selection
Use `.venv/bin/fixswap recover-multi --discover --until-reserve` for diagnostics only. For an explicitly selected test process use `--pid 1234` (repeatable), optionally with `--apply`. Identity is resolved at invocation through URI Bus; check PID immediately before invoking. `--identities-file identities.json` reads JSON directly and reports missing files. Discovery cannot be combined with apply.

### Recovery wizard
Run `.venv/bin/fixswap recover` in a terminal for interactive dry-run selection. For isolated test processes only, add `--apply` and type APPLY after selecting rows. No identities file required.

### Recovery pacing (0.9.44)
The rate limiter includes batch safety, read and verification time. No unused time is banked. The requested rate is not a physical disk bandwidth guarantee.

### Benchmark-based backend selection (0.9.45)

In a disposable Linux VM with active swap, generate a report:

```sh
sudo env PYTHONPATH=src python3 lab/compare_pages.py --confirm-disposable-vm --repeats 3 > reports/page-comparison.json
```

Use the report explicitly with `fixswap recover --backend auto --benchmark-report reports/page-comparison.json` (also supported by recover-loop and recover-multi). The selector recomputes median confirmed throughput, rejects failed trials and requires 3–5 successful trials per eligible backend. No report means no automatic selection. Reports are operator-supplied evidence, not authenticated or bound to hardware/kernel. Existing authorization and safety checks remain mandatory. No automatic retry with another backend after an execution failure.

### Uncrash bridge

`fixswap uri proc://fixswap/protection/status` — read-only discovery. See docs/uncrash-bridge.md.

Reactive protection: see [docs/protection-watch.md](docs/protection-watch.md).

See [snapshot request contract](docs/snapshot-request.md) for Uncrash advisory events.

## 0.9.49 — TUI protection status

`fixswap tui` queries `protection/status` through the existing background worker every 30 seconds when idle. Service status is advisory; snapshot verification remains unavailable. No snapshot is triggered. Root user sessions report service status unknown.

### Adaptive page batches

See [adaptive batch documentation](docs/adaptive-batch.md). Existing recovery commands automatically use adaptive batches with process-vm-readv.

### Cancel a TUI campaign
Press X to stop scheduling new batches. Q requests cancellation and waits for the current batch. A single Apply operation is not interrupted.

Recovery timing reports: see [live profiler](docs/live-profiler.md).

Large memory benchmark: see [docs/large-benchmark.md](docs/large-benchmark.md).

See [local Uncrash transport](docs/uncrash-transport.md) for the optional advisory exchange.

### Multi-process pressure resume
With `recover-multi --until-reserve --auto-resume --max-wait-seconds 120`, pressure stops can pause and resume at 1 MiB/s after three samples with CPU PSI below 40%, memory and I/O full PSI below 1%, and available RAM above reserve + 7 percentage points. Wait budget is shared across the campaign. Hard safety limits remain unchanged. A persistently busy machine may never resume. Attempted batches count against the original budget even if interrupted.

### Experimental differential CPU policy (0.9.59)
`recover-multi --until-reserve --cpu-policy differential` samples initial CPU PSI and adjusts the rate between batches. Above 50% CPU PSI the rate is capped at 4 MiB/s, with hard stop at 80%. Memory and I/O limits remain unchanged. Baseline is a single sample, not causal attribution. Report includes `cpu_baseline` and per-batch `controller_cpu_seconds` (current process only). Invalid initial CPU PSI or >=80% refuses apply. Use small authorized tests first.

### Kernel-aware recovery (0.9.60)
`fixswap uri proc://fixswap/kernel/assess` samples global swap counters over two seconds. `recover-multi --until-reserve --kernel-aware` checks before each campaign batch and exits if global swap usage is already declining by at least 4 MiB/s, growing by more than 1 MiB/s, or swap-out is at least 4 MiB/s (unless the observe rule takes precedence). This is an optional conservative gate, not a causal attribution or a background daemon. Existing PSI and identity checks remain in force. No sysctl changes.

### Slab diagnostics (0.9.61)

`sudo .venv/bin/fixswap uri proc://fixswap/slab/analyze --args '{"limit":20}'`

Read-only report: global Slab/SReclaimable/SUnreclaim in KiB, estimated allocated slab pages in bytes, top caches and current VFS pressure. Missing permissions produce a partial report. VFS subtotal is a selected set of cache names, not an estimate of immediately reclaimable RAM. Never adds slab to MemAvailable or writes sysctl. Snapshot is not atomic.

### 0.9.62: cgroup safety guard

`fixswap uri proc://fixswap/cgroup/assess --args '{"pid":30513,"required_bytes":16777216}'` reports cgroup v2 ancestor headroom. Active page recovery checks each read group against memory.high and memory.max, with 16 MiB additional headroom. Unknown or unsupported cgroup layouts stop active recovery. No cgroup settings are changed. This is a conservative snapshot, not an atomic reservation or guarantee against OOM. Requires a visible host cgroup v2 hierarchy at /sys/fs/cgroup; namespaced mounts may not expose host ancestors. Root cgroup is not subject to these limits.

## Workload classification (0.9.63)

Read-only hints: `fixswap uri proc://fixswap/workload/classify --args '{"limit":40,"min_swap_mib":16}'`. Names and cgroups are heuristics, not authorization. Suggested exclusions and priorities are advisory only; existing recovery policy is unchanged.

### Workload scoring (0.9.64)
Read-only: `fixswap uri proc://fixswap/workload/score --args '{"limit":40}'`.
Opt-in dynamic ranking: `recover-multi --until-reserve --workload-score` with explicit identities. Scores combine workload priority, logarithmic swap size and bounded deltas of major faults and CPU ticks. Major faults are not necessarily swap faults. Missing samples are not proof of inactivity. Sensitive name hints receive zero score in this mode only; this is not a security boundary. Existing guards remain mandatory. No migration cost model yet.

### Sensitive process guard (0.9.65)

Active page recovery and legacy reclaim refuse protected workload metadata or unreadable identity/metadata. Checks occur before opening remote memory and before each read/advice batch. No CLI override. Diagnostic query: `fixswap uri proc://fixswap/workload/protection --args '{"pid":30513}'`. Classification is heuristic, not authorization or an OS security boundary; process exec/cgroup changes can race checks. Dry runs remain metadata-only. Explicitly authorize only trusted targets. The guard adds proc reads per batch; benchmark on the target host before large campaigns.

### Session protection inventory (0.9.66)

`fixswap uri proc://fixswap/protection/sessions --args '{"limit":40,"min_swap_mib":16}'`
reports candidate coding agents, JVMs, runtimes and VMs, with cumulative cgroup OOM
counters. This is metadata-only advice, not a session backup or authorization.
The Uncrash receiver and snapshot integrity verification remain external work.

### Targeted proc scanner (0.9.67)

Recovery campaigns now request fresh ranking only for explicitly authorized PIDs (at most 100), excluding exhausted candidates in dynamic mode. Global discovery remains unchanged. This avoids repeated host-wide scans and prevents unrelated large processes from crowding authorized candidates out of the top 100. Identity checks and all page-engine guards remain unchanged. No stale safety data is cached.

Read-only targeted diagnostic: `fixswap uri proc://fixswap/process/rank --args '{"pids":[30513,269640],"limit":20,"min_swap_mib":1}'`. PID selection is not authorization.

### Unified diagnostics (0.9.68)
`fixswap serve` exposes an on-demand Unified diagnostics panel. `fixswap tui`
uses F2 kernel, F3 slab, F4 workload score, F5 session inventory and F6 selected
PID cgroup. Escape returns to the process view; arrows scroll the report.
Both use the same read-only URI Bus routes. No new mutation endpoints are added.
Session inventory does not establish snapshot coverage. Slab details may require
additional permissions; do not run the browser server as root merely for this.

### 0.9.69 diagnostic telemetry
WWW and TUI each reuse a bounded process-local diagnostic cache (kernel 2s,
slab 60s, workload score 10s). Session and cgroup reports are uncached.
Direct URI operations and recovery safety checks remain fresh. No background
sampler, cross-process sharing or automatic calibration is implemented yet.

### Activity history (0.9.70)
Dynamic workload ranking smooths CPU ticks and major faults with a 10-second EMA time constant. History is local to a campaign; gaps over 60 seconds reset smoothing. Diagnostic score reports still use two samples. Safety checks remain fresh.

### Shared diagnostic telemetry (0.9.71)
Run `fixswap telemetry listen` as your normal user in a separate terminal.
Use `fixswap telemetry stats` or `fixswap telemetry workloads` to query it.
Launch `FIXSWAP_SHARED_TELEMETRY=1 fixswap serve` or `FIXSWAP_SHARED_TELEMETRY=1 fixswap tui` to opt in. Same UID only; private Unix socket, no privileged operations. Kernel/slab/workloads only; safety checks and session/cgroup views remain fresh. No background sampling; requests populate the cache. If the service is unavailable, opted-in views report an error. After an unclean shutdown remove a stale socket only after confirming the service is stopped.

### Passive recovery calibration
`fixswap uri proc://fixswap/policy/calibrate --args '{"reserve":20,"windows":3,"interval":2}'` recommends a conservative initial rate and batch. It never authorizes recovery or changes kernel settings. Existing recovery guards remain independent.

### Bounded autonomous controller (0.9.73)

`fixswap autonomous --identities-file identities.json --cycles 10 --total-mib 64`
observes fresh calibration windows and emits JSON lines. Add `--apply` only after
reviewing identities. Two consecutive recover recommendations are required;
protect or an unsuccessful recovery stops the run. The total budget covers
attempted MiB across cycles. No automatic discovery or restart. This is a bounded
foreground controller, not yet a persistent systemd daemon.

### Cross-cycle OOM guard (0.9.74)
Autonomous campaigns track user.slice and system.slice memory.events across calibration cycles. Historical counters establish a baseline; increases or resets stop campaigns. Missing counters stop apply mode. No snapshot or restoration is executed. Uncrash receiver remains external.

### 0.9.75: passive monitoring benchmark

`make benchmark-monitor` compares idle Python with repeated read-only calibration, alternating trial order. `make benchmark-monitor-docker` runs the same test in a bounded container. RSS peak is cumulative for the benchmark process; CPU percentage is relative to one core. Container `/proc` metrics can describe the host, not just the container. Neither benchmark changes swap or sysctl. For active backend comparison use the existing `lab/compare_pages.py --confirm-disposable-vm` inside a disposable Linux guest with configured swap, never on a production host. No Docker or QEMU result is implied by a local run.

### 0.9.76 lifecycle fix
Autonomous dry-run accepts URI Bus envelopes and reports active and skipped identities each cycle. Missing processes do not require editing the original authorization file. In-flight recovery errors still stop the campaign.

### Autonomous diagnostics (0.9.77)
Each cycle includes calibration, decision_trace, version and newly_skipped; final summary includes mode counts and CPU time. Thresholds unchanged.

### 0.9.78 experimental adaptive recovery
Use `fixswap autonomous --adaptive --identities-file identities.json` (dry-run by default). With explicit `--apply`, starts at 1 MiB/s and adjusts only within the fresh calibration ceiling, after successful bounded batches. Post-batch calibration is observational, not proof of causal benefit. Existing guards and budget remain mandatory.

### 0.9.79: managed diagnostic services (systemd user)

Run without sudo: `fixswap managed-service install --identities-file identities.json`,
then `fixswap managed-service start`, `status`, `logs`, or `stop`.
Use `--target telemetry` for the separate telemetry unit. Existing units are not overwritten.
The legacy privileged `fixswap service` command is unchanged and is not the new diagnostic service.
No automatic enable, restart, active recovery or watchdog is provided. Autonomous runs are bounded
at 10000 cycles; a protection stop requires manual review. CPUQuota=10% of one CPU and
MemoryMax=256M are experimental limits; user permissions may restrict diagnostics.

### Persistent campaign budget
For explicitly authorized active campaigns, use `autonomous --apply --budget-db /private/path/campaign.db` with the usual arguments. Reuse the same database and identical identity list and total budget after restart. Keep the database in a private directory. Reservations are never refunded, including after errors. Diagnostic systemd units remain unchanged.

### 0.9.81 storage diagnostics
`fixswap uri proc://fixswap/storage/topology` maps active swap to physical devices and reports filesystem capacity. `fixswap uri proc://fixswap/storage/assess --args '{"seconds":2}'` samples disk counters. Optional `autonomous --storage` adds one second of advisory telemetry per cycle. No thresholds are relaxed; no SMART commands, TRIM, cleanup or scheduler changes are performed. Unknown topology is reported, not guessed.

### 0.9.82: proposed Hostguard snapshot exchange
`autonomous --hostguard-snapshot /path/to/snapshot.json` consumes an optional
read-only JSON snapshot with schema `fixswap.hostguard.snapshot/v1`, local
`boot_id`, `monotonic_s` (same boot/clock namespace), and `storage` containing
`fixswap.storage.assess/v1` with devices and warnings. Maximum age 15 seconds.
Publish atomically using rename. Missing or invalid snapshots fall back to
local URI Bus storage/assess. This is a proposed exchange contract, not a
verified Hostguard native API. Data is advisory only; local recovery guards
remain mandatory. FixOS optimization remains external and manual.

### Short recovery windows
`fixswap uri proc://fixswap/policy/window --args '{"seconds":10}'` measures IO full PSI counter deltas. `autonomous --recovery-window` adds a conservative pre-calibration gate; it does not override avg10 or authorize reads.


## License

Licensed under Apache-2.0.
