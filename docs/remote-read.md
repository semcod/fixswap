# Experimental process_vm_readv backend

`fixswap pages --pid PID --backend process-vm-readv --limit-mib 4 --rate-mib 1` is a dry run. Apply requires explicit expected identity and --apply. The default remains pread. No automatic fallback or automatic migration. The backend reads one byte per selected swapped page, discards it, and checks pagemap afterward. The final observed MiB/s includes scanning and waiting; it is not physical disk throughput. The terminal continues to display global memory during execution.

Unlike an open proc mem descriptor, process_vm_readv addresses a numeric PID. Identity checks cannot eliminate the PID reuse race; use only isolated cooperative test processes. Mapping changes, kernel permissions, cgroup limits and blocking I/O remain limitations. No active swap was available in the test environment. No claim of successful swap-in is made.
