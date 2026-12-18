# Experimental page recovery 0.9.25

Based on the local 0.9.24 archive, not the published GitHub checkout. Uses pagemap and one-byte pread on a pinned proc mem descriptor. No payload logging. Explicit process identity required for apply. Default dry run. No automatic execution. Limits: 16 MiB default, 64 MiB maximum, scan at most 262144 pages in private writable mappings reporting swap. Rate is a requested-page pacing ceiling, not a physical I/O limit. Checks RAM reserve plus five percentage points and PSI before each read; missing PSI aborts. A blocking kernel read cannot be interrupted by this budget. Mapping changes and concurrent process activity can affect observations. No guarantee of freeing swap slots or maintaining residency. Test only on a disposable process in an isolated VM. No swap was available in the development environment.

`fixswap uri proc://fixswap/process/identity --args '{"pid":1234}'`

`fixswap pages --pid 1234 --limit-mib 4 --rate-mib 1`

For apply, pass `--apply --expected-identity` with the exact JSON identity returned by the first command. Do not use on production until VM validation.
