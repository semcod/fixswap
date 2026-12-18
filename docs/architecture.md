# Architecture and operational boundaries

CLI/NL/DSL -> local contract -> UriBus -> policy/handlers -> Linux kernel. Auto uses the bus for observe, decide, configure, react, reclaim and restore. Older CLI paths still bypass it. URTLogStore records bus operations; local JSONL records controller events. These are separate stores, not a fully replayable event-sourced system.

## Process identity (0.8.3)
At startup the controller resolves every allowed PID through `proc://fixswap/process/identity`. Identity consists of PID, Linux boot ID and /proc/PID/stat starttime (ticks). The reclaim handler checks identity before and after opening pidfd, after scanning mappings, and before each batch. PIDFD prevents signalling a replacement process; identity checks reduce PID reuse risk. Mapping changes within the same process remain possible. No guarantee that MADV_WILLNEED actually pages in the advised range.

## Safety
Dry-run by default; no swapoff, process termination or cache flush. Auto reclaim is opt-in by PID, limited to 4 MiB advised per minute. Never use privileged shared-kernel Docker for global sysctl tests. Test inside QEMU first. No hard 20% RAM guarantee. Normal exit restores owned swappiness; crash/power loss may not. Missing URI Bus prevents auto from running.
