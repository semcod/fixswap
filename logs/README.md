# Logs

Local JSONL schema `fixswap.event/v1`: id (UUID), timestamp (UTC), type, process_uri, resource_urn, correlation_id, data. Controller events use `proc://fixswap/memory/auto`. `auto.reclaim.plan` includes expected_identity; `auto.reclaim.result` reports advised_bytes, not recovered bytes. `auto.reclaim.error` records refusal or failure. URI Bus PLAN/LOG is separate. Use `--event-log PATH` and `--uri-state PATH`; keep root-owned state directories, restrict access, rotate logs externally. `fixswap report PATH` counts event types. No upstream schema compliance asserted.

`setup.recommended`: hardware inventory, candidate policy, eligibility, notes and confidence; emitted by setup with --event-log and by auto --hardware. Inventory contains local device paths; treat logs as local diagnostic data.

Matrix runner captures build/runtime stdout and stderr per service; no kernel writes.

HTTP configurator test results: `reports/tests-0.9.2.txt`. URI Bus retains its own operation history.

0.9.3: live monitoring queries use URI Bus PLAN/LOG when the upstream runtime is available. The browser does not persist its chart history. HTTP errors are returned without internal exception details for the new routes.

0.9.4 operator simulation emits auto.decision, auto.error and auto.stopped into a bounded in-memory buffer with correlation IDs. It does not write these events to disk.

Console queries use the existing URI Bus audit store. Plans are not executed or persisted by the console.

Diagnostics projection uses auto.decision and auto.error; counts are per sample in the bounded operator buffer.

Benchmark ranking consumes auto.decision samples; no new kernel mutation or event type. URI Bus audit is delegated to its runtime.

Service lifecycle audit: journald service.request/service.error; controller JSONL in /var/lib/fixswap/events.jsonl.

`auto.recovery`: result `none`, `restored`, `old_boot`, or `conflict`. Conflict retains the journal and requires operator review.

Hardware probe uses URI Bus audit records for benchmark/probe; no kernel mutations.

Native codec probe retains existing URI routing; missing_codecs is returned in the result. No new persistent event type.

Kernel matrix stdout is a JSON measurement report, not a URI Bus event.

`policy.autotune`: read-only recommendation and candidate evidence, URI `proc://fixswap/policy/autotune`.

0.9.14: auto.reclaim.plan records the selected batch and limit; auto.reclaim.result records advised bytes, not recovered bytes.

0.9.15: Autotune web queries use existing URI Bus audit; no new persistent event type.

Workload inventory is a read-only URI query; upstream URTLog integration remains unverified.

JSONL rotation: 8 MiB + four archives; see docs/retention.md.

`auto.candidates`: read-only ranking; authorized=false does not grant migration permission.

`auto.reclaim.feedback`: outcome, cooldown, observed_swap_reduction_kib, rss_delta_kib, advised_bytes. `auto.reclaim.feedback.error`: measurement failure.

0.9.20: workload/services and ollama/unload use existing URI Bus audit. No automatic retries or new event schema.

Policy registry operations use URI Bus PLAN/LOG; actual upstream runtime not verified.

Adaptive polling changes event frequency; timestamps remain authoritative.

`auto.psi.subscription`: active sources and subscription errors. `auto.psi.wakeup`: source of early observation.

`auto.decision` may contain `controller_usage` and RES-001.
