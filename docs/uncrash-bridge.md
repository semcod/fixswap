# Uncrash bridge (experimental)

Read-only URI operations: `proc://fixswap/protection/status` and `proc://fixswap/protection/plan`.
Status checks PATH and, for non-root users, the conventional `uncrash.service` user unit with a two-second timeout. The unit name is an assumption, not an upstream contract. Active service does not prove a usable snapshot. No snapshot, restart, or restore is executed. Plan accepts a sample with ram, mempsi, iopsi, cpupsi percentages and optional reserve (20–80). Missing metrics defer. This is advisory, not an OOM predictor or cgroup-aware guard.
