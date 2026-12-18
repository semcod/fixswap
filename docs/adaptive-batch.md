# Adaptive page batches (0.9.50)

Active process_vm_readv starts at 32 pages and adapts between 8 and 128.
Under low PSI and a batch execution time below 10 ms it doubles; at 50 ms
or moderate pressure it halves. Timing excludes pacing sleep. Hard pressure
and RAM reserve checks remain before every batch. pread and dry-run remain
single-page. Existing URI and CLI arguments are unchanged.

Report fields: batch_pages (initial), max_batch_pages (largest planned or
initial size), final_batch_pages (next size), batch_adjustments.
The limit is pages, not physical I/O bytes; kernel read-ahead may exceed it.
The controller cannot interrupt a blocking syscall. No live swap benchmark
was performed for this release. Larger batches increase the interval between
safety checks; test on a disposable VM before production use.
