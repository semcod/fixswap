# URI Bus adoption
Upstream: https://pypi.org/project/uribus/ (0.1.0). PLAN/LOG stored by UrtLogStore. Local CLI actor uses OS UID; roles are local routing labels, not a remote authentication boundary. Each invocation gets a fresh idempotency key; durable retry deduplication is not implemented. Direct URI CLI is dry-run only. Auto retains its existing process lock and local rollback. Custom policy targets other than 1 and 60 fail closed in the bus adapter. Automatic reclaim remains disabled pending real VM tests. Existing WellManifest adoption is provisional.

0.8.1: `proc://fixswap/swap/restore` accepts the original kernel value (0–200)
and verifies the expected current value. Auto routes feedback through the bus.
The real runtime integration test is skipped when the dependency is absent;
this is not evidence of upstream compatibility.
