# Uncrash receipt v1

Read-only URI `proc://fixswap/protection/receipt` accepts `request` and `receipt` objects. Receipt fields: schema `fixswap.uncrash.snapshot-receipt.v1`, request_id, completed_at (Unix seconds), state `completed`, manifest_sha256 (lowercase hex). Both completion and validation must occur within the original 30-second window. A valid receipt is not authenticated, does not verify actual manifest bytes, and does not authorize recovery. No transport or replay store is implemented. Uncrash must implement the matching contract separately.
