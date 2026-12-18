# Policy deployment

Stage a validated policy with `fixswap deploy stage --policy policies/memory.json`. The returned SHA-256 identifies its canonical content. Activate with `fixswap deploy activate --version HASH` (first activation); later activations require `--expected CURRENT_HASH`. Roll back with `fixswap deploy rollback --expected CURRENT_HASH`. Export with `fixswap deploy export --out local.json`, then use `fixswap auto --policy-file local.json` in dry-run mode.

The registry is local and caller-owned. Activation is explicit and changes registry metadata only; it does not hot-reload the controller or write kernel settings. URI operation: proc://fixswap/policy/registry. Do not expose this filesystem-writing operation to HTTP or an untrusted caller. Do not run registry commands as root in user-controlled directories. Upstream WellManifest and URI Bus runtime remain unverified. No automatic benchmark-based approval is implemented.
