# Large benchmark (disposable VM only)

Run from the repository with dependencies installed. No swap configuration is changed. The benchmark allocates a dedicated child, requests MADV_PAGEOUT, and refuses to proceed unless at least 90% of the target is swapped. Only that child is recovered; cleanup may terminate that child. Existing 64 MiB operation ceiling and PSI checks remain in force.

    sudo env PYTHONPATH=src .venv/bin/python lab/large_benchmark.py --confirm-disposable-vm --size-mib 64 --backend process-vm-readv --rate-mib 4

Repeat for pread and sizes 256, 1024, 4096 in a disposable guest with sufficient RAM and swap. The report measures recovery-only wall time, controller CPU time, PSI stall deltas, net VmSwap change, page observations and phase timings. Integrity checks one sentinel byte per page, not every byte. Confirmation requires at least 90% net recovery and budget completion. This lab calls the low-level recovery engine directly, like page_benchmark.py; it does not exercise URI Bus overhead. No actual swap benchmark was executed during development.
