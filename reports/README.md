# Release report 0.8.3

Evidence: [unit test transcript](tests-0.8.3.txt). 40 discovered, 39 passed, 1 skipped (real uribus missing). Four new tests cover process identity, PID reuse refusal, invalid PID and handler registration. No Docker/QEMU or kernel mutation tests performed. Prior synthetic benchmark results are not performance evidence. Release gate for production: real bus roundtrip, PID reuse and mapping churn in guest, pressure benchmark, rollback and error propagation.

0.9.0: tests-0.9.0.txt records unit tests; setup-matrix.json contains synthetic recommendations, not measured performance.

Matrix execution evidence: `reports/matrix/summary.json` and local test logs.

See `tests-0.9.2.txt` for local HTTP and regression tests.

0.9.7: tests-0.9.7.txt contains local test output; Docker/QEMU not run.

0.9.8: tests-0.9.8.txt records 65 tests, one skipped. No privileged integration test.

0.9.9: see tests-0.9.9.txt; 69 tests, one skipped.

0.9.11: codecs-local.json is a synthetic workload with mocked safety guard; tests-0.9.11.txt is actual unittest output.

Kernel matrix reports: retain guest inventory, counter deltas, exit status and scheduler delay.

Autotune candidates are observational only; see docs/autotune.md.

0.9.14: tests-0.9.14.txt records local regression tests; no kernel benchmark was run.

0.9.15: tests-0.9.15.txt records local unit/HTTP results; URI runtime skipped. Node syntax check passed. Docker/QEMU and browser rendering not run.

See tests-0.9.16.txt for local regression results. Docker/QEMU not executed.

Report reads retained JSONL segments in chronological order.

0.9.18: tests-0.9.18.txt records local unit tests; real URI integration skipped.

0.9.19: observational reclaim feedback; see tests-0.9.19.txt.

0.9.20: tests-0.9.20.txt records local unit tests; API responses mocked.

0.9.21: see tests-0.9.21.txt for local regression results.

See tests-0.9.22.txt for regression results; polling savings are theoretical, not measured.

0.9.23: see tests-0.9.23.txt; mocked PSI events, not kernel benchmark.

0.9.24: tests-resource budget results in tests-0.9.24.txt.
