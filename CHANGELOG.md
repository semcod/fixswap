# 0.5.0

## [Unreleased]

## [0.9.77] - 2026-12-18

### Docs
- Update CHANGELOG.md
- Update README.md

### Other
- Update VERSION
- Update reports/autonomous-dry-0976-patched.jsonl
- Update reports/calibration-0976.json
- Update uv.lock

## [0.9.76] - 2026-12-18

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_activity_history.py
- Update tests/test_autonomous.py
- Update tests/test_calibration.py
- Update tests/test_dashboard.py
- Update tests/test_lifecycle_envelope.py
- Update tests/test_monitor_benchmark.py
- Update tests/test_oom_watch.py
- Update tests/test_telemetry.py
- Update tests/test_telemetry_service.py

### Other
- Update .gitignore
- Update Makefile
- Update VERSION
- Update compose.yaml
- Update lab/monitor_benchmark.py
- Update reports/autonomous-dry-0974.jsonl
- Update reports/autonomous-dry-0976.jsonl
- Update reports/autonomous-dry-retry.jsonl
- Update reports/monitor-benchmark-local.json
- Update reports/tests-0.9.67.txt
- ... and 10 more files

Local policy contract, typed events, report projection and adoption inventory.

0.6.0: reactive auto, anomaly catalogue, conservative protection and rollback.

## 0.7.0
- Observational feedback, replay, ranking and cooldown on deterioration.

## 0.8.0
Optional URI Bus adapter, six registered operations, auto observation/decision/configuration routing, handler tests. SDK integration unverified.

## 0.8.1
- Require URI Bus for auto; route feedback and restore through handlers.
- Add real dependency integration test and Compose service.

## 0.8.2
- Experimental URI reactive planning and bounded reclaim.

## 0.8.3
- PID identity guard and URI query.
- Documentation index, log contract and release evidence.

## 0.9.0
Hardware inventory and policy recommendation via URI Bus; optional hardware-aware auto; NL/DSL setup; synthetic matrix and documentation.

## 0.9.1
- Added seven Compose compatibility profiles and mandatory URI round-trip probe.
- Added per-service evidence and blocked status reporting.

## 0.9.2
- Read-only local browser configurator, automatic port and browser launch.

## 0.9.3
- Live monitoring and process ranking via URI Bus; fix missing query parameter handling.
- HTTP tests: 50 passed, 1 skipped (upstream uribus unavailable).

## 0.9.4
- Browser-controlled read-only simulation worker via URI Bus; bounded event history; corrected JavaScript newline escaping.

## 0.9.5
Web console NL/DSL/URI; read-only queries and dry-run plans.

## 0.9.6
Read-only anomaly dashboard, bounded history and JSON export.

## 0.9.7
Observational benchmark CLI and browser ranking through URI Bus. See docs/benchmark.md.

## 0.9.8
Experimental systemd worker and local socket controls; see docs/service.md.

## 0.9.9
- Durable auto rollback journal and recovery via URI Bus.
- Four recovery tests using temporary sysctl files.

0.9.10: bounded hardware probe, synthetic compression measurements; see docs/hardware-probe.md.

## 0.9.11
Native LZ4 and ZSTD userspace probe, optional system libraries, explicit missing-codec reporting.

## 0.9.12
- Read-only guest kernel benchmark and configuration validation.

## 0.9.13
- Read-only autotune via URI Bus, policy export and evidence filtering.

## 0.9.14
Adaptive reclaim plans (4–64 MiB), policy cap and round-robin explicit PID allowlist.

## 0.9.15
- Web Autotune and read-only adaptive reclaim plan through URI Bus.
- HTTP validation and regression test.

## 0.9.16
Read-only workload inventory via URI Bus and HTTP; no automatic workload actions.

## 0.9.17
- Bounded JSONL rotation and streaming reports.

## 0.9.18
Read-only process ranking through URI Bus and optional auto discovery.

## 0.9.19
- URI reclaim observations and adaptive cooldown.

## 0.9.20
- Add bounded local workload API queries and guarded Ollama unload handler.

## 0.9.21
Versioned policy registry, explicit activation, conflict detection and rollback.

## 0.9.22
- Optional adaptive polling and interruptible wait.

## 0.9.23
Optional PSI wakeups, periodic fallback, CLI sys import fix.

## 0.9.24
Soft self-resource budget and RES-001; see docs/resource-budget.md.

## 0.9.25
Experimental pagemap/pread recovery, explicit identity, bounded scan, pidfd fallback for x86_64/aarch64. See docs/page-recovery.md.

## 0.9.26
- Add measured terminal dashboard for pages and auto, with non-TTY fallback and tests.

## 0.9.27
- Experimental process-vm-readv backend, final observed residency rate, tests. See docs/remote-read.md.

## 0.9.28
- Bounded guest-only page recovery benchmark with MADV_PAGEOUT and integrity check.

## 0.9.29
- Repeated guest comparison with conservative recommendation, CPU and PSI measurements.

## 0.9.30
Read-only curses TUI with history and URI-routed dry-run planning.

## 0.9.31
- Asynchronous read-only TUI ranking and planning; one outstanding URI call. Shutdown waits for the current call.

## 0.9.32
- Explicit single-use TUI apply for matching 4 MiB plan; separate execution session.

## 0.9.33
- Batch process_vm_readv, bounded prefix accounting and safety checks per batch.

## 0.9.34
- Bounded recovery campaign via URI Bus with per-batch feedback.

## 0.9.35
- Optional adaptive recovery rate between batches; fail closed on invalid PSI.

## 0.9.36
- Optional bounded automatic resume after pressure/reserve stops; three safe samples and identity verification.
- Three regression tests.

## 0.9.37
- Explicit multi-process allowlist, shared budget and sequential URI campaigns.

## 0.9.38
- Optional dynamic multi-process ranking with bounded headroom and no-progress exclusion.
- Two regression tests.

## 0.9.39
- Explicit auto recovery mode and bounded TUI campaign.
- Two routing/scope tests; live migration not verified.

## 0.9.40
- Dynamic recovery prioritizes observed major faults and CPU activity among authorized candidates. First sample falls back to swap size.

## 0.9.41
- Coalesce adjacent pagemap checks; report stage timings. Safety checks and rate limits unchanged.

## 0.9.42
- Add diagnostic discovery, explicit PID selection and direct identity file input.

## 0.9.43
Interactive recover wizard with explicit selection and APPLY confirmation.

## 0.9.44
- Recovery pacing subtracts elapsed batch work from the requested interval, without banking unused credit. Safety checks and limits unchanged.

## 0.9.45
- Explicit benchmark-driven backend selection in recovery CLI commands; four new unit tests.

## 0.9.46
- Optional read-only Uncrash discovery and protection advice.

## 0.9.47
- Optional reactive Uncrash advisory with hysteresis and cooldown.

## 0.9.48
- Versioned advisory snapshot request events; no snapshot execution.

## 0.9.49 — TUI protection status

`fixswap tui` queries `protection/status` through the existing background worker every 30 seconds when idle. Service status is advisory; snapshot verification remains unavailable. No snapshot is triggered. Root user sessions report service status unknown.

## 0.9.50

- Adaptive process_vm_readv batches (8–128 pages), retaining safety checks.
- Report batch adjustments and maximum/final sizes.

## 0.9.51
- Advisory snapshot receipt validation; no authenticated snapshot claims.

## 0.9.52
- Cooperative TUI campaign cancellation with X or Q; current bounded batch completes.

## 0.9.53
- Aggregate recovery phase timings and expose dominant phase in CLI and TUI.

## 0.9.54
- Add disposable-VM large-memory benchmark with bounded recovery batches and phase/CPU/PSI reporting.

## 0.9.55
- Add bounded UID-authenticated Unix socket advisory exchange and receiver helper.
- Add replay guard and five transport tests.

## 0.9.56
- Carry adaptive rate across dynamic batches; report actual rate and pressure-stop metrics.

## 0.9.57
- Optional bounded multi-process recovery resume after pressure stops; three stable samples, unchanged hard limits, shared wait budget.

## 0.9.58
Opt-in workstation CPU policy for dynamic multi recovery; strict remains default.

## 0.9.59
- Experimental differential CPU policy and per-batch CPU time.

## 0.9.60
- Optional kernel-aware gate and read-only swap/slab telemetry via URI Bus.

## 0.9.61
- Read-only slab and VFS diagnostics via URI Bus.

## 0.9.62
- Read-only cgroup v2 ancestor safety guard and URI query; fail closed on missing metrics.

## 0.9.63
- Add read-only workload classification URI and six tests.

## 0.9.64
- Advisory workload score and opt-in dynamic ranking.

## 0.9.65
- Enforce metadata-based sensitive workload exclusion in both active recovery engines; add diagnostic URI and regression tests.

## 0.9.66
- Read-only session protection inventory and hierarchical OOM counters via URI Bus.

## 0.9.67
- Targeted fresh proc ranking for authorized recovery candidates; preserve global discovery and identity guards.
- Add regression tests for bounded selection and exhausted candidates.

## 0.9.68
- Shared read-only diagnostic views for TUI and local WWW.
- Bounded on-demand queries; no new mutation routes.

## 0.9.69
- Bounded diagnostic telemetry cache and additional workload hints.

## 0.9.70
- Time-weighted activity EMA in recovery ranking; raw rates retained. Reset on missing identity, counter regression or long gaps.

## 0.9.71
- Opt-in same-UID shared diagnostic telemetry socket and CLI; no recovery authority.

## 0.9.72
Passive recovery calibration URI; bounded multi-sample recommendations, no automatic application.

## 0.9.73
- Bounded autonomous controller with explicit identities, dry-run default, hysteresis and shared attempt budget.

## 0.9.74
Cross-cycle cgroup OOM guard for autonomous campaigns; advisory only.

## 0.9.75
- Add read-only baseline/calibration benchmark, Docker target and regression tests.

## 0.9.76

Fix URI Bus envelope handling in autonomous calibration and kernel-aware recovery. Skip unavailable or changed authorized identities before batches; never authorize replacements. In-flight failures remain fail-closed.

## 0.9.77
- Fix autonomous CLI output call and preserve fail-closed recovery discovery error handling.
