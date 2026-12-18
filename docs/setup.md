# Hardware-aware setup (0.9.0)
`fixswap setup --profile ai --policy-out policies/local.json` discovers resources via URI Bus and writes a new policy (never overwrites). `fixswap auto --hardware --profile ai` uses the suggested low/high values. Dry run by default. `--apply` is for validated host deployments only. Setup does not create swap, enable compression or change kernel settings.

Inventory reads procfs, sysfs and visible cgroup v2 ancestors. Container markers and cgroup limits are conservative hints, not a complete namespace/security detector. VM detection is not implemented. Swap files and stacked block devices may have unknown backing media. CPU quota and affinity are considered; CPU speed and compression throughput are not measured. Available RAM is host MemAvailable, not container headroom. Restricted environments are not eligible for hardware-mode writes.

Policy candidates: low=1; high=20 for HDD/unknown, 60 for SSD/NVMe, 100 for zRAM-only (60 for AI). Reserve defaults to 20%, hysteresis 5 points. These are hypotheses, not measured optima. zRAM size is logical, consumes physical RAM, and is only a recommendation. Disk swap size is a rough candidate, not suitable for sizing hibernation. Never resize live swap automatically.

Benchmark in isolated VM with identical workload and initial state; repeat each candidate at least three times. Compare p95 interactive latency, completion time, PSI, swap rates, OOM and CPU. Reject OOM configurations; rank only comparable workloads. No real benchmark executed in this release.
