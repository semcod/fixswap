"""Linux process identity, stable across PID reuse within a boot."""
from pathlib import Path

def identity(pid):
    if type(pid) is not int or pid <= 1:
        raise ValueError('invalid PID')
    raw = Path(f'/proc/{pid}/stat').read_text()
    fields = raw.rsplit(')', 1)[1].split()
    return {'pid': pid, 'start_ticks': int(fields[19]), 'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip()}

def verify(pid, expected):
    if identity(pid) != expected:
        raise ValueError('PID identity changed; refusing reclaim')


def live_identities(items, identify=verify):
    active, skipped = [], []
    for item in items:
        try:
            identify(item['pid'], item)
        except (FileNotFoundError, ProcessLookupError, PermissionError, ValueError) as exc:
            skipped.append(dict(pid=item['pid'], reason=type(exc).__name__))
        else:
            active.append(item)
    return active, skipped
