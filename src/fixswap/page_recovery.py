"""Experimental bounded page fault recovery; never logs memory contents."""
import os
import ctypes as C
import struct
import time
import math
from pathlib import Path
from . import memory
from .identity import identity, verify
from .sensitive_guard import require as require_safe
from .cgroup_guard import assess as assess_cgroup

PAGE = os.sysconf('SC_PAGE_SIZE')
SWAPPED = 1 << 62
PRESENT = 1 << 63


def state(fd, address):
    raw = os.pread(fd, 8, address // PAGE * 8)
    if len(raw) != 8:
        raise OSError('short pagemap read')
    return struct.unpack('=Q', raw)[0]


def states(fd, pages):
    """Coalesce adjacent entries, without reading gaps or caching state."""
    out = []
    i = 0
    while i < len(pages):
        j = i + 1
        while j < len(pages) and pages[j] == pages[j-1] + PAGE:
            j += 1
        raw = os.pread(fd, (j-i)*8, pages[i]//PAGE*8)
        if len(raw) != (j-i)*8:
            raise OSError('short pagemap read')
        out.extend(v for (v,) in struct.iter_unpack('=Q', raw))
        i = j
    return out


def addresses(fd, mappings, scan_pages):
    remaining = scan_pages
    for lo, hi in mappings:
        while lo < hi and remaining:
            count = min(4096, (hi-lo)//PAGE, remaining)
            if not count:
                break
            raw = os.pread(fd, count*8, lo//PAGE*8)
            if len(raw) != count*8:
                raise OSError('short pagemap scan')
            for i, (entry,) in enumerate(struct.iter_unpack('=Q', raw)):
                if entry & SWAPPED and not entry & PRESENT:
                    yield lo+i*PAGE
            lo += count*PAGE
            remaining -= count
        if not remaining:
            break


def vm_swap(pid):
    for line in Path(f'/proc/{pid}/status').read_text().splitlines():
        if line.startswith('VmSwap:'):
            return int(line.split()[1])
    return None


class IOVec(C.Structure):
    _fields_ = [('base', C.c_void_p), ('length', C.c_size_t)]


def read_remote_batch(pid, pages):
    """Read one byte per page; return completed prefix, never contents."""
    if not 1 <= len(pages) <= 128:
        raise ValueError('invalid batch size')
    libc = C.CDLL(None, use_errno=True)
    fn = getattr(libc, 'process_vm_readv', None)
    if fn is None:
        raise OSError('process_vm_readv unavailable')
    fn.argtypes = [C.c_int, C.POINTER(IOVec), C.c_ulong,
                   C.POINTER(IOVec), C.c_ulong, C.c_ulong]
    fn.restype = C.c_ssize_t
    buf = (C.c_ubyte * len(pages))()
    local = IOVec(C.addressof(buf), len(pages))
    remote = (IOVec * len(pages))(*(IOVec(addr, 1) for addr in pages))
    try:
        n = fn(pid, C.byref(local), 1, remote, len(pages), 0)
        if n < 0:
            err = C.get_errno()
            raise OSError(err, os.strerror(err))
        if n > len(pages):
            raise OSError('invalid read count')
        return n
    finally:
        C.memset(C.addressof(buf), 0, len(pages))


def read_remote(pid, address):
    if read_remote_batch(pid, [address]) != 1:
        raise OSError('short memory read')
    return True


def batches(items, size, limit):
    from itertools import islice
    it = iter(islice(items, limit))
    while True:
        group = list(islice(it, size))
        if not group:
            return
        yield group


def next_batch_size(size, elapsed, pressures):
    """Conservative feedback; grow only under low pressure and short calls."""
    mem, io, cpu = pressures
    if not all(math.isfinite(v) and 0 <= v <= 100 for v in pressures):
        return 8
    if elapsed >= .05 or mem >= 1 or io >= 1 or cpu >= 25:
        return max(8, size // 2)
    if elapsed < .01 and mem < .5 and io < .5 and cpu < 10:
        return min(128, size * 2)
    return size


def pacing_delay(batch_bytes, rate_mib, elapsed):
    """No accumulated credit: slow batches never permit a later burst."""
    return max(0.0, batch_bytes / (rate_mib * 1024**2) - elapsed)


def recover(pid, reserve=20, limit_mib=16, rate_mib=4, apply=False, expected_identity=None, backend="pread", cpu_policy="strict"):
    if cpu_policy not in ("strict", "workstation", "differential"):
        raise ValueError("invalid CPU policy")
    if backend not in ("pread", "process-vm-readv"):
        raise ValueError("unsupported backend")
    if not all(type(v) is int for v in (reserve,limit_mib,rate_mib)):
        raise ValueError("integer parameters required")
    if type(pid) is not int or pid<=1 or pid==os.getpid() or not 20<=reserve<=80 or not 1<=limit_mib<=64 or not 1<=rate_mib<=16:
        raise ValueError('invalid recovery parameters')
    if apply and expected_identity is None:
        raise ValueError('explicit expected_identity required')
    expected = expected_identity or identity(pid)
    verify(pid, expected)
    if apply: require_safe(pid, expected)
    from .reclaim import ranges
    from .auto import psi
    started=time.monotonic()
    result = dict(backend=backend, pid=pid, apply=apply, selected_pages=0, read_pages=0, present_after=0, errors=0, before=memory(), vm_swap_before_kib=vm_swap(pid))
    # Open proc files once: descriptors refer to the original process, not a reused PID.
    with open(f'/proc/{pid}/pagemap','rb',buffering=0) as pm:
        verify(pid, expected)
        mappings=list(ranges(pid))
        if apply: require_safe(pid, expected)
        mem = open(f'/proc/{pid}/mem','rb',buffering=0) if apply and backend == "pread" else None
        try:
            verify(pid, expected)
            size = 32 if backend == 'process-vm-readv' and apply else 1
            result['batch_pages'] = size
            result['read_calls'] = 0
            result['timing_seconds'] = dict(safety=0.0, recheck=0.0, read=0.0, verify=0.0, throttle=0.0)
            timing = result['timing_seconds']
            from itertools import islice
            pending = iter(islice(addresses(pm.fileno(), mappings, 262144), limit_mib*1024**2//PAGE))
            result['max_batch_pages'] = size
            result['batch_adjustments'] = 0
            while True:
                group = list(islice(pending, size))
                if not group:
                    break
                result['max_batch_pages'] = max(result['max_batch_pages'], len(group))
                result['selected_pages'] += len(group)
                if not apply:
                    continue
                t=time.monotonic()
                batch_started=t
                verify(pid, expected)
                m=memory()
                pressures = (psi('memory','full'), psi('io','full'), psi('cpu','some'))
                if m['available_kib'] - len(group)*PAGE/1024 <= m['total_kib']*(reserve+5)/100 or any(not math.isfinite(value) or value<0 or value>=threshold for value,threshold in zip(pressures,(5,5,80 if cpu_policy != "strict" else 50))):
                    result['stop_detail'] = dict(available_kib=m['available_kib'], total_kib=m['total_kib'], reserve_pct=reserve+5, memory_full=pressures[0], io_full=pressures[1], cpu_some=pressures[2], batch_pages=len(group))
                    timing['safety'] += time.monotonic()-t
                    result['stop']='pressure or reserve'; break
                guard=assess_cgroup(pid, len(group)*PAGE)
                if not guard['allowed']:
                    result['stop_detail']=guard
                    result['stop']='cgroup safety guard'
                    timing['safety'] += time.monotonic()-t
                    break
                timing['safety'] += time.monotonic()-t
                t=time.monotonic()
                group = [addr for addr, entry in zip(group, states(pm.fileno(), group)) if entry&SWAPPED and not entry&PRESENT]
                timing['recheck'] += time.monotonic()-t
                if not group:
                    continue
                try:
                    verify(pid, expected)
                    require_safe(pid, expected)
                    t=time.monotonic()
                    result['read_calls'] += 1
                    if backend == 'process-vm-readv':
                        n = read_remote_batch(pid, group)
                    else:
                        n = len(os.pread(mem.fileno(),1,group[0]))
                    timing['read'] += time.monotonic()-t
                    t=time.monotonic()
                    result['read_pages'] += n
                    verify(pid, expected)
                    for entry in states(pm.fileno(), group[:n]):
                        if entry&PRESENT and not entry&SWAPPED:
                            result['present_after']+=1
                    timing['verify'] += time.monotonic()-t
                    if n != len(group):
                        result['errors']+=1
                        result['stop']='partial read'; break
                except OSError:
                    result['errors']+=1
                    result['stop']='read error'; break
                t=time.monotonic()
                if backend == 'process-vm-readv':
                    new_size = next_batch_size(size, t-batch_started, pressures)
                    result['batch_adjustments'] += int(new_size != size)
                    size = new_size
                delay = pacing_delay(len(group)*PAGE, (1 if cpu_policy == "workstation" else min(4, rate_mib)) if cpu_policy != "strict" and pressures[2]>=50 else rate_mib, t-batch_started)
                if delay:
                    time.sleep(delay)
                timing['throttle'] += time.monotonic()-t
        finally:
            if mem: mem.close()
    verify(pid, expected)
    result['final_batch_pages'] = size
    result['vm_swap_after_kib']=vm_swap(pid)
    result['after']=memory()
    result['observed_present_bytes']=result['present_after']*PAGE
    result['elapsed_seconds']=max(time.monotonic()-started, 1e-9)
    result['observed_mib_per_second']=result['observed_present_bytes']/1024**2/result['elapsed_seconds']
    result.setdefault('stop','scan complete' if apply else 'dry-run')
    return result


def main(argv):
    import argparse, json
    from .bus import Session
    p=argparse.ArgumentParser(description='Experimental page recovery via URI Bus')
    p.add_argument('--backend',choices=['pread','process-vm-readv'],default='pread')
    p.add_argument('--pid',type=int,required=True)
    p.add_argument('--reserve',type=int,default=20)
    p.add_argument('--limit-mib',type=int,default=16)
    p.add_argument('--rate-mib',type=int,default=4)
    p.add_argument('--expected-identity',type=json.loads)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--no-ui',action='store_true')
    p.add_argument('--state',default='.fixswap-uribus')
    a=vars(p.parse_args(argv)); apply=a.pop('apply'); path=a.pop('state'); no_ui=a.pop('no_ui')
    try:
        with Session(path,apply=apply) as session:
            from .terminal import Dashboard
            ui=Dashboard(a['reserve'],enabled=not no_ui)
            result=ui.watch(lambda: session.call('pages/recover',a),apply)
            payload=result.get('result',result)
            if 'after' in payload:
                ui.draw(payload['after'], 'FINISHED' if apply else 'DRY RUN COMPLETE', f"{payload['backend']} | resident {payload['present_after']} pages | {payload['observed_mib_per_second']:.2f} MiB/s | {payload['stop']}")
            print(json.dumps(result,indent=2))
    except (OSError,ValueError,RuntimeError,ImportError) as e:
        p.exit(1,f'page recovery stopped: {e}\n')
