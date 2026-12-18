# 0.5.0

## [Unreleased]

## [0.9.82] - 2026-12-19

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_adaptive_recovery.py
- Update tests/test_budget.py
- Update tests/test_decision_trace.py
- Update tests/test_hostguard_adapter.py
- Update tests/test_managed_service.py
- Update tests/test_storage.py

### Other
- Update VERSION
- Update reports/autonomous-adaptive-0978.jsonl
- Update reports/autonomous-dry-0978.jsonl
- Update reports/autonomous-storage-0981.jsonl
- Update reports/nvme-diagnostics.txt
- Update reports/recovery-active-256.jsonl
- Update reports/storage-diagnostics.txt
- Update reports/storage-topology-0981.json
- Update reports/tests-0.9.76.txt
- Update reports/tests-0.9.77.txt
- ... and 6 more files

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
- Fix CLI summary serialization; add calibration pressure attribution and cycle diagnostics.

## 0.9.78
Optional bounded feedback controller and post-batch calibration.

## 0.9.79
- Opt-in user systemd diagnostic units and management CLI; no automatic restart or apply.

## 0.9.80
Optional durable SQLite campaign budget. Reservations are charged before recovery and never refunded.

## 0.9.81
- Read-only storage topology, capacity and diskstats telemetry; optional autonomous diagnostics.

## 0.9.82
- Optional advisory Hostguard snapshot exchange and local fallback.
