"""Read-only swap, zRAM mm_stat, PSI, and cgroup v2 evidence (HST-03).

Strictly passive: never invokes swapoff, never forces reclaim, and never
grants execution or mutation authority.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Mapping, Sequence


SCHEMA = "fixswap.zram-evidence/v1"
ACTIVE_SWAP_OUT_THRESHOLD_MIB_S = 0.1
MEMORY_PSI_SOME_THRESHOLD_PCT = 5.0


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None


def _parse_int_limit(raw: str | None) -> int | None:
    if raw is None or raw == "" or raw in {"max", "infinity"}:
        return None
    try:
        value = int(raw)
        return value if value >= 0 else None
    except ValueError:
        return None


def _parse_kv_ints(raw: str | None) -> dict[str, int]:
    out: dict[str, int] = {}
    if not raw:
        return out
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            try:
                out[parts[0]] = int(parts[1])
            except ValueError:
                continue
    return out


def _read_zram_mm_stat(zram_dir: Path) -> dict[str, Any]:
    disksize_bytes = _parse_int_limit(_read_text(zram_dir / "disksize"))
    comp_algorithm = _read_text(zram_dir / "comp_algorithm")
    mm_raw = _read_text(zram_dir / "mm_stat")
    orig_data_bytes: int | None = None
    compr_data_bytes: int | None = None
    mem_used_total_bytes: int | None = None
    compression_ratio: float | None = None
    if mm_raw:
        tokens = mm_raw.split()
        try:
            if len(tokens) >= 1:
                orig_data_bytes = int(tokens[0])
            if len(tokens) >= 2:
                compr_data_bytes = int(tokens[1])
            if len(tokens) >= 3:
                mem_used_total_bytes = int(tokens[2])
        except ValueError:
            orig_data_bytes = compr_data_bytes = mem_used_total_bytes = None
        if orig_data_bytes is not None and compr_data_bytes is not None and compr_data_bytes > 0:
            compression_ratio = round(orig_data_bytes / compr_data_bytes, 3)
    return {
        "name": zram_dir.name,
        "disksize_bytes": disksize_bytes,
        "comp_algorithm": comp_algorithm,
        "orig_data_bytes": orig_data_bytes,
        "compr_data_bytes": compr_data_bytes,
        "mem_used_total_bytes": mem_used_total_bytes,
        "compression_ratio": compression_ratio,
    }


def read_swap_devices(proc: Path = Path("/proc"), sys_block: Path = Path("/sys/block")) -> dict[str, Any]:
    """Parse /proc/swaps and zRAM mm_stat, separating logical zRAM from disk swap."""
    swaps_text = _read_text(proc / "swaps")
    if swaps_text is None:
        return {
            "status": "unknown",
            "reason": "proc_swaps_unreadable",
            "devices": [],
            "zram": [],
            "zram_used_bytes": None,
            "zram_logical_total_bytes": None,
            "zram_mem_used_total_bytes": None,
            "disk_swap_used_bytes": None,
            "disk_swap_total_bytes": None,
            "total_swap_used_bytes": None,
            "total_swap_capacity_bytes": None,
            "used_pct": None,
        }

    devices: list[dict[str, Any]] = []
    zram_used = 0
    zram_logical_total = 0
    disk_used = 0
    disk_total = 0
    for line in swaps_text.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 5:
            continue
        filename = parts[0]
        dev_type = parts[1]
        try:
            size_bytes = int(parts[2]) * 1024
            used_bytes = int(parts[3]) * 1024
            priority = int(parts[4])
        except ValueError:
            continue
        is_zram = os.path.basename(filename).startswith("zram")
        devices.append(
            {
                "filename": filename,
                "type": dev_type,
                "size_bytes": size_bytes,
                "used_bytes": used_bytes,
                "priority": priority,
                "is_zram": is_zram,
            }
        )
        if is_zram:
            zram_used += used_bytes
            zram_logical_total += size_bytes
        else:
            disk_used += used_bytes
            disk_total += size_bytes

    zram_entries: list[dict[str, Any]] = []
    zram_mem_used_sum = 0
    has_mem_used = False
    if sys_block.is_dir():
        try:
            for entry in sorted(sys_block.iterdir()):
                if entry.name.startswith("zram") and entry.is_dir():
                    stat = _read_zram_mm_stat(entry)
                    zram_entries.append(stat)
                    if isinstance(stat.get("mem_used_total_bytes"), int):
                        zram_mem_used_sum += stat["mem_used_total_bytes"]
                        has_mem_used = True
        except OSError:
            pass

    total_used = zram_used + disk_used
    total_capacity = zram_logical_total + disk_total
    used_pct = round(100.0 * total_used / total_capacity, 3) if total_capacity > 0 else 0.0

    return {
        "status": "observed",
        "devices": devices,
        "zram": zram_entries,
        "zram_used_bytes": zram_used,
        "zram_logical_total_bytes": zram_logical_total,
        "zram_mem_used_total_bytes": zram_mem_used_sum if has_mem_used else None,
        "disk_swap_used_bytes": disk_used,
        "disk_swap_total_bytes": disk_total,
        "total_swap_used_bytes": total_used,
        "total_swap_capacity_bytes": total_capacity,
        "used_pct": used_pct,
    }


def _parse_pressure(raw: str | None) -> dict[str, dict[str, float]] | None:
    if not raw:
        return None
    out: dict[str, dict[str, float]] = {}
    for line in raw.splitlines():
        parts = line.split()
        if not parts or parts[0] not in {"some", "full"}:
            continue
        vals: dict[str, float] = {}
        for token in parts[1:]:
            if "=" not in token:
                continue
            key, val = token.split("=", 1)
            if key not in {"avg10", "avg60", "avg300", "total"}:
                continue
            try:
                num = float(val)
                if math.isfinite(num) and num >= 0:
                    vals[key] = num
            except ValueError:
                continue
        if vals:
            out[parts[0]] = vals
    return out or None


def read_psi(proc: Path = Path("/proc")) -> dict[str, Any]:
    """Parse Linux PSI files under /proc/pressure/{cpu,memory,io}."""
    cpu = _parse_pressure(_read_text(proc / "pressure" / "cpu"))
    memory = _parse_pressure(_read_text(proc / "pressure" / "memory"))
    io = _parse_pressure(_read_text(proc / "pressure" / "io"))
    observed = any(item is not None for item in (cpu, memory, io))
    return {
        "status": "observed" if observed else "unknown",
        "cpu": cpu,
        "memory": memory,
        "io": io,
    }


def _normalize_cgroup_rel(cgroup_rel_path: str) -> str:
    stripped = cgroup_rel_path.strip().lstrip("/")
    if not stripped:
        raise ValueError("cgroup path must not be empty")
    rel = Path(stripped)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError(f"invalid cgroup path (traversal forbidden): {cgroup_rel_path!r}")
    return rel.as_posix()


def read_cgroup_swap_events(
    cgroup_rel_path: str,
    cgroup_root: Path = Path("/sys/fs/cgroup"),
) -> dict[str, Any]:
    """Read cgroup v2 memory/swap counters and sum ancestor memory.events.high."""
    rel_posix = _normalize_cgroup_rel(cgroup_rel_path)
    root_resolved = cgroup_root.resolve()
    target = (root_resolved / rel_posix).resolve()
    try:
        rel_resolved = target.relative_to(root_resolved).as_posix()
    except ValueError as exc:
        raise ValueError(f"cgroup path escapes cgroup root: {cgroup_rel_path!r}") from exc

    if not target.is_dir():
        return {
            "path": rel_resolved,
            "exists": False,
            "status": "unknown",
            "reason": "cgroup_not_found",
        }

    memory_current_bytes = _parse_int_limit(_read_text(target / "memory.current"))
    memory_swap_current_bytes = _parse_int_limit(_read_text(target / "memory.swap.current"))
    memory_swap_max_bytes = _parse_int_limit(_read_text(target / "memory.swap.max"))
    memory_events = _parse_kv_ints(_read_text(target / "memory.events"))

    ancestor_high_events = 0
    ancestors_checked: list[str] = []
    cur = target.parent
    while cur != cur.parent:
        if not cur.is_relative_to(root_resolved) or cur == root_resolved:
            break
        ancestors_checked.append(cur.relative_to(root_resolved).as_posix())
        ev = _parse_kv_ints(_read_text(cur / "memory.events"))
        ancestor_high_events += int(ev.get("high", 0))
        cur = cur.parent

    return {
        "path": rel_resolved,
        "exists": True,
        "status": "observed",
        "memory_current_bytes": memory_current_bytes,
        "memory_swap_current_bytes": memory_swap_current_bytes,
        "memory_swap_max_bytes": memory_swap_max_bytes,
        "memory_events": memory_events,
        "ancestor_high_events": ancestor_high_events,
        "ancestors_checked": ancestors_checked,
    }


def _memory_psi_some_avg10(psi: Mapping[str, Any]) -> float | None:
    mem = psi.get("memory")
    if not isinstance(mem, Mapping):
        return None
    some = mem.get("some")
    if not isinstance(some, Mapping):
        return None
    val = some.get("avg10")
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
        return float(val)
    return None


def assess_swap_evidence(
    *,
    proc: Path = Path("/proc"),
    sys_block: Path = Path("/sys/block"),
    cgroup_root: Path = Path("/sys/fs/cgroup"),
    cgroups: Sequence[str] = (),
    calibration_result: Mapping[str, Any] | None = None,
    kernel_swap_out_mib_s: float | None = None,
    prev_swap_summary: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble read-only swap, zRAM, PSI, and cgroup evidence (no mutations)."""
    swap = read_swap_devices(proc=proc, sys_block=sys_block)
    psi = read_psi(proc=proc)
    cgroup_reports = [read_cgroup_swap_events(cg, cgroup_root=cgroup_root) for cg in cgroups]

    signals: list[str] = []
    if swap["status"] == "observed":
        disk_used = swap["disk_swap_used_bytes"]
        zram_used = swap["zram_used_bytes"]
        if isinstance(disk_used, int) and disk_used > 0:
            signals.append("DISK_SWAP_ACTIVE")
        elif isinstance(zram_used, int) and zram_used > 0:
            signals.append("ZRAM_ONLY_OCCUPANCY")

        if isinstance(prev_swap_summary, Mapping) and prev_swap_summary.get("status") == "observed":
            prev_zram_total = prev_swap_summary.get("zram_logical_total_bytes")
            prev_total_used = prev_swap_summary.get("total_swap_used_bytes")
            cur_zram_total = swap["zram_logical_total_bytes"]
            cur_total_used = swap["total_swap_used_bytes"]
            if (
                isinstance(prev_zram_total, int)
                and isinstance(cur_zram_total, int)
                and isinstance(prev_total_used, int)
                and isinstance(cur_total_used, int)
                and cur_zram_total > prev_zram_total
                and cur_total_used >= prev_total_used
            ):
                signals.append("ZRAM_DENOMINATOR_GROWTH_ONLY")

    if (
        isinstance(kernel_swap_out_mib_s, (int, float))
        and not isinstance(kernel_swap_out_mib_s, bool)
        and math.isfinite(kernel_swap_out_mib_s)
        and kernel_swap_out_mib_s >= ACTIVE_SWAP_OUT_THRESHOLD_MIB_S
    ):
        signals.append("ACTIVE_SWAP_OUT")

    mem_psi = _memory_psi_some_avg10(psi)
    if mem_psi is not None and mem_psi >= MEMORY_PSI_SOME_THRESHOLD_PCT:
        signals.append("MEMORY_PSI_PRESSURE")

    if any(
        int(cg.get("ancestor_high_events") or 0) > 0
        or int((cg.get("memory_events") or {}).get("high") or 0) > 0
        for cg in cgroup_reports
    ):
        signals.append("CGROUP_MEMORY_HIGH_EVENTS")

    calibration_mode: str | None = None
    if isinstance(calibration_result, Mapping):
        mode = calibration_result.get("mode")
        if mode in {"recover", "defer", "protect", "observe"}:
            calibration_mode = str(mode)
            signals.append(f"CALIBRATION_{calibration_mode.upper()}")

    unknown = (
        swap["status"] != "observed"
        or psi["status"] != "observed"
        or any(cg.get("status") != "observed" for cg in cgroup_reports)
    )
    status = "unknown" if unknown else "observed"

    return {
        "schema": SCHEMA,
        "status": status,
        "swap": swap,
        "psi": psi,
        "cgroups": cgroup_reports,
        "kernel_swap_out_mib_s": kernel_swap_out_mib_s,
        "calibration_mode": calibration_mode,
        "signals": signals,
        "classification": "SIGNAL_NOT_CAUSE",
        "causality": "UNKNOWN",
        "swapoff_allowed": False,
        "forced_reclaim_allowed": False,
        "execution_authority": False,
    }
