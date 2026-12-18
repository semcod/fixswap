"""Conservative additive increase / multiplicative decrease between batches."""
import math
from .auto import psi


def next_rate(current, ceiling, available_pct, reserve, pressures, cpu_policy="strict", baseline=None):
    if len(pressures) != 3 or any(not math.isfinite(p) or p < 0 for p in pressures):
        return 0
    if cpu_policy not in ("strict", "workstation", "differential"):
        raise ValueError("invalid CPU policy")
    mem, io, cpu = pressures
    if available_pct <= reserve + 5 or mem >= 5 or io >= 5 or cpu >= (80 if cpu_policy != "strict" else 50):
        return 0
    if cpu_policy == "differential":
        if baseline is None or not math.isfinite(baseline) or not 0 <= baseline < 80:
            return 0
        if available_pct <= reserve + 10 or mem >= 1 or io >= 1 or cpu-baseline > 5:
            return min(4 if cpu >= 50 else ceiling, max(1, current // 2))
        cap = min(ceiling, 4) if cpu >= 50 else ceiling
        return min(cap, current + 1 if cpu-baseline < 2 else current)
    if cpu_policy == "workstation" and cpu >= 50:
        return 1
    if available_pct <= reserve + 10 or mem >= 1 or io >= 1 or cpu >= 25:
        return max(1, current // 2)
    return min(ceiling, current + 1)


def pressures():
    return tuple(psi(resource, kind) for resource, kind in [('memory','full'),('io','full'),('cpu','some')])
