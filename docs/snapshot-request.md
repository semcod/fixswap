# Snapshot request v1

`auto --protect-uncrash --event-log logs/events.jsonl` emits `auto.protection.request` through the URI Bus request handler on eligible warning recommendations. This is an advisory event, not a delivered request or completed snapshot. The receiver must validate expiry, deduplicate request_id, recheck local pressure and authorize capture independently. No Uncrash API is assumed. Never replay expired requests. A future receiver must return a correlated receipt and independently validate the snapshot before reporting protection verified.
