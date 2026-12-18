# 0.5.0

## [Unreleased]

## [0.9.41] - 2026-12-18

### Docs
- Update CHANGELOG.md
- Update README.md

### Test
- Update tests/test_ranking.py

### Other
- Update VERSION
- Update reports/tests-0.9.41.txt
- Update uv.lock

## [0.9.40] - 2026-12-18

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/README.md
- Update docs/auto-recovery.md

### Test
- Update tests/test_remote_read.py

### Other
- Update VERSION
- Update reports/tests-0.9.40.txt
- Update uv.lock

## [0.9.39] - 2026-12-18

### Docs
- Update README.md

## [0.9.38] - 2026-12-18

### Docs
- Update CHANGELOG.md
- Update README.md
- Update docs/recovery-resume.md

### Test
- Update tests/test_multi_recovery.py
- Update tests/test_recovery_rate.py
- Update tests/test_resume.py

### Other
- Update VERSION
- Update reports/tests-0.9.35.txt
- Update reports/tests-0.9.36.txt
- Update reports/tests-0.9.37.txt
- Update reports/tests-0.9.38.txt
- Update uv.lock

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

## 0.9.40
- Integrate dynamic multi-process SWAP recovery, adaptive rate and automatic backend selection into `fixswap auto`; SIGUSR1 pause/resume and live recovered/ETA events.

## 0.9.41
- Activity-aware process ranking (state/CPU ticks, running processes deprioritized) and `--backend auto` selection for recover-loop/recover-multi.
