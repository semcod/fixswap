# PSI event-driven monitoring

`fixswap auto --adaptive --event-driven` subscribes to kernel PSI triggers (memory full and I/O full: 50 ms per 1 s; CPU some: 250 ms per 1 s). Each trigger has a separate descriptor. POLLPRI wakes the existing URI Bus observation and policy cycle; it does not authorize a kernel configuration change. Periodic sampling remains active, with a one-second maximum poll timeout for shutdown checks. If subscription fails (including unprivileged trigger restrictions), periodic sampling continues. Missing mandatory observation metrics still stop the existing controller. No guarantee of immediate response or exact RAM reserve.

## Verification
Mocked descriptor tests cover wakeup, stop and denied subscriptions. Real PSI subscription and Docker/QEMU remain unverified. No kernel tuning was performed. Local WellManifest conventions retained; upstream conformance not verified.
