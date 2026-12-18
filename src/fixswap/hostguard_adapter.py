"""Proposed read-only snapshot exchange; not a native Hostguard API."""
import json
import math
import os
import stat
import time
from pathlib import Path


def read_snapshot(path, max_age=15):
    fd=os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>65536:
            raise ValueError('invalid snapshot file')
        raw=f.read(65537)
    if len(raw)>65536: raise ValueError('snapshot too large')
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get('schema')!='fixswap.hostguard.snapshot/v1':
        raise ValueError('unsupported snapshot schema')
    if data.get('boot_id')!=Path('/proc/sys/kernel/random/boot_id').read_text().strip():
        raise ValueError('snapshot boot mismatch')
    ts=data.get('monotonic_s')
    if type(ts) not in (int,float) or not math.isfinite(ts) or not 0<=time.monotonic()-ts<=max_age:
        raise ValueError('stale snapshot')
    storage=data.get('storage')
    if not isinstance(storage,dict) or storage.get('schema')!='fixswap.storage.assess/v1' or not isinstance(storage.get('devices'),dict) or not isinstance(storage.get('warnings'),list):
        raise ValueError('invalid storage payload')
    return dict(storage,advisory_only=True,source='hostguard-exchange',trusted_for_execution=False)


def storage_report(call, path=None):
    error=None
    if path:
        try: return read_snapshot(path)
        except (OSError,ValueError,TypeError) as exc: error=type(exc).__name__
    from .bus_result import unwrap
    result=unwrap(call('storage/assess',{'seconds':1}))
    return dict(result,source='local-proc',fallback_reason=error,advisory_only=True)
