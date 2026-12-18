"""Read-only discovery and protection advice; no snapshot or restart execution."""
import math
import os
import shutil
import subprocess


def status():
    installed = shutil.which('uncrash') is not None
    service = 'unknown'
    # Never query root's user bus on behalf of a different desktop user.
    if os.geteuid() != 0 and shutil.which('systemctl'):
        try:
            r = subprocess.run(['systemctl', '--user', 'is-active', 'uncrash.service'],
                               capture_output=True, text=True, timeout=2, check=False)
            value = r.stdout.strip()
            if value in {'active', 'inactive', 'failed', 'activating', 'deactivating'}:
                service = value
        except (OSError, subprocess.TimeoutExpired):
            pass
    return {'cli_on_path': installed, 'service': service,
            'snapshot_verified': False, 'protection_verified': False,
            'apply': False}


def advice(sample, reserve=20):
    if type(reserve) not in (int, float) or not 20 <= reserve <= 80:
        raise ValueError('invalid reserve')
    values = [sample.get(k) for k in ('ram', 'mempsi', 'iopsi', 'cpupsi')]
    if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 100 for v in values):
        return {'risk': 'unknown', 'action': 'defer', 'apply': False}
    ram, mem, io, cpu = values
    risk = 'critical' if ram <= 10 else 'warning' if ram <= reserve else 'normal'
    if ram <= 10 or mem >= 5 or io >= 5 or cpu >= 50:
        action = 'defer'
    elif ram <= reserve:
        action = 'request-lightweight-snapshot'
    else:
        action = 'normal-schedule'
    return {'risk': risk, 'action': action, 'apply': False}
