# Reactive controller 0.6.0

Implemented: MEM-001 (recommend review only), MEM-002 (<reserve), MEM-003 (<5%), MEM-004 (drop >=2 percentage points/s), SWP-001 (both directions >=4 MiB/s), SWP-002 (>=90%), SWP-003 (no swap), CPU-001 (CPU PSI some avg10 >=50%), PSI-001 (memory full avg10 >=5%), PSI-002 (IO full avg10 >=5%), OOM-001 (counter increase), CFG-001 (external change after own write), SYS-001 (permission check), SYS-002 (missing metrics), SYS-003 (IO failure), SYS-004 (30s cooldown).

Pending: MEM-005 leak trend, SWP-004 cold page identification, SWP-005 page-in effectiveness, IO-001 disk latency, ZRM-001 compression efficiency, CGR-001 per-cgroup pressure. These are not automatically detected yet.

Protect mode freezes tuning; emergency does not kill processes. Automatic page-in disabled until validated in a VM. No hard RAM threshold guarantee. SIGINT/SIGTERM restores initial swappiness if still owned; SIGKILL/power loss cannot restore. --once --apply restores immediately. Global sysctl only on host or isolated VM, never privileged shared-kernel container. JSONL events are local WellManifest-inspired contracts, not verified upstream. Logs require rotation by operator. Thresholds are initial heuristics, not measured optimum.

## FBK-001 — observed deterioration after setting change
Compare consecutive sample windows. A score increase >5 pauses further tuning for 30 seconds; no automatic rollback under pressure. This is observational, not proof of causation. Counter resets invalidate the window.

## SYS-005 — PID identity mismatch (0.8.3)
Reclaim refuses a changed PID/starttime/boot identity. Auto logs `auto.reclaim.error` if the error propagates as an exception. This is a documented condition, not yet a separately emitted anomaly ID. Automatic reclaim remains opt-in and experimental.

RES-001: controller soft resource budget exceeded or RSS unavailable; skip optional discovery and reclaim.
