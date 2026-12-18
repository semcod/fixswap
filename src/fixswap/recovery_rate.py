"""Conservative additive increase / multiplicative decrease between batches."""
import math
from .auto import psi


def next_rate(current, ceiling, available_pct, reserve, pressures, cpu_policy="strict"):
    if len(pressures) != 3 or any(not math.isfinite(p) or p < 0 for p in pressures):
        return 0
    if cpu_policy not in ("strict", "workstation"):
        raise ValueError("invalid CPU policy")
    mem, io, cpu = pressures
    if available_pct <= reserve + 5 or mem >= 5 or io >= 5 or cpu >= (80 if cpu_policy == "workstation" else 50):
        return 0
    if cpu_policy == "workstation" and cpu >= 50:
        return 1
    if available_pct <= reserve + 10 or mem >= 1 or io >= 1 or cpu >= 25:
        return max(1, current // 2)
    return min(ceiling, current + 1)


def pressures():
    return tuple(psi(resource, kind) for resource, kind in [('memory','full'),('io','full'),('cpu','some')])
