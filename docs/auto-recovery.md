# Auto recovery integration (0.9.40)

`fixswap auto` now hosts the bounded multi-process SWAP-to-RAM recovery engine
alongside swappiness observation/control:

```sh
sudo fixswap auto --reserve 20 --recover-swap \
  --identities "$(cat identities.json)" --adaptive-rate \
  --backend auto --rate-mib 4 --max-rate-mib 16 \
  --recover-budget-mib 16 --recover-batch-mib 16 --apply
```

- `--recover-swap` requires an explicit JSON list passed with `--identities`
  (objects returned by `proc://fixswap/process/identity`). Processes not in the
  list are never recovered. Missing identities fail closed.
- Each auto cycle uses the dynamic multi-process campaign (`until-reserve`) with
  a shared requested budget (`--recover-budget-mib`, default 16) and bounded
  batches (`--recover-batch-mib`, default 16). Ranking is refreshed between
  batches, no-progress candidates are excluded, and recovery stops at the
  `--reserve` threshold (+5 percentage points) or on PSI pressure.
- `--adaptive-rate` uses the existing conservative AIMD policy between
  `--rate-mib` (default 4) and `--max-rate-mib` (default 16). `--backend auto`
  selects `process-vm-readv` when available and falls back to `pread`.
- Events: `auto.swap_recovery.progress` for each batch, `auto.swap_recovery` per
  auto cycle with recovered/attempted MiB, cumulative recovered bytes, swap used
  and ETA, `auto.recovery.paused` / `auto.recovery.resumed` on `SIGUSR1`, and
  `auto.swap_recovery.error` on failure (recovery is disabled for the session).
- `SIGINT`/`SIGTERM` still cancel the controller and restore swappiness through
  the existing recovery journal. `--resource-budget` limits optional recovery
  cycles with `RES-001`. ETA is an estimate; no `swapoff` is performed.
