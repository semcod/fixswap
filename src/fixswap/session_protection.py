"""Read-only session candidates and OOM counters; never claim snapshot coverage."""
from pathlib import Path
from .workload_classifier import inventory
from .sensitive_guard import assess


def oom_events(root=Path('/sys/fs/cgroup')):
    result = {}
    for name in ('user.slice', 'system.slice'):
        try:
            data = dict(line.split() for line in (root/name/'memory.events').read_text().splitlines())
            counts = {key: int(data[key]) for key in ('oom', 'oom_kill')}
            if any(v < 0 for v in counts.values()):
                raise ValueError('negative counter')
            result[name] = counts
        except (OSError, ValueError, KeyError):
            result[name] = None
    return result


def report(limit=40, min_swap_mib=16, *, discover=inventory, guard=assess, events=oom_events):
    source = discover(limit=limit, min_swap_mib=min_swap_mib)
    rows = []
    for row in source['rows']:
        category = row['category']
        if category not in ('coding-agent', 'jvm', 'runtime', 'virtual-machine'):
            continue
        protection = guard(row['pid'], row['identity'])
        rows.append(dict(pid=row['pid'], identity=row['identity'], category=category,
                         swap_kib=row['swap_kib'], authorized=False,
                         state='unverified' if protection['allowed'] else 'excluded',
                         snapshot_verified=False, restore_verified=False,
                         recommendation='review-session-coverage' if protection['allowed'] else 'do-not-read-memory'))
    return dict(schema='fixswap.session-protection/v1', rows=rows,
                oom_events=events(), oom_scope='cumulative hierarchical counters; not incident timestamps',
                scope='top swap candidates; not complete session inventory',
                protection_verified=False, apply=False)
