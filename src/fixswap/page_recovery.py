"""Experimental bounded page fault recovery; never logs memory contents."""
import os
import ctypes as C
import struct
import time
import math
from pathlib import Path
from . import memory
from .identity import identity, verify

PAGE = os.sysconf('SC_PAGE_SIZE')
SWAPPED = 1 << 62
PRESENT = 1 << 63


def state(fd, address):
    raw = os.pread(fd, 8, address // PAGE * 8)
    if len(raw) != 8:
        raise OSError('short pagemap read')
    return struct.unpack('=Q', raw)[0]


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


def read_remote(pid, address):
    """Fault one byte without retaining or returning target contents."""
    libc = C.CDLL(None, use_errno=True)
    fn = getattr(libc, 'process_vm_readv', None)
    if fn is None:
        raise OSError('process_vm_readv unavailable')
    fn.argtypes = [C.c_int, C.POINTER(IOVec), C.c_ulong,
                   C.POINTER(IOVec), C.c_ulong, C.c_ulong]
    fn.restype = C.c_ssize_t
    buf = C.c_ubyte()
    local = IOVec(C.addressof(buf), 1)
    remote = IOVec(address, 1)
    try:
        n = fn(pid, C.byref(local), 1, C.byref(remote), 1, 0)
        if n != 1:
            err = C.get_errno() if n < 0 else 5
            raise OSError(err, os.strerror(err))
        return True
    finally:
        buf.value = 0


def recover(pid, reserve=20, limit_mib=16, rate_mib=4, apply=False, expected_identity=None, backend="pread"):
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
    from .reclaim import ranges
    from .auto import psi
    started=time.monotonic()
    result = dict(backend=backend, pid=pid, apply=apply, selected_pages=0, read_pages=0, present_after=0, errors=0, before=memory(), vm_swap_before_kib=vm_swap(pid))
    # Open proc files once: descriptors refer to the original process, not a reused PID.
    with open(f'/proc/{pid}/pagemap','rb',buffering=0) as pm:
        verify(pid, expected)
        mappings=list(ranges(pid))
        mem = open(f'/proc/{pid}/mem','rb',buffering=0) if apply and backend == "pread" else None
        try:
            verify(pid, expected)
            for addr in addresses(pm.fileno(), mappings, 262144):
                if result['selected_pages'] >= limit_mib*1024**2//PAGE:
                    break
                result['selected_pages'] += 1
                if not apply:
                    continue
                verify(pid, expected)
                m=memory()
                if m['available_kib'] <= m['total_kib']*(reserve+5)/100 or any(not math.isfinite(value) or value>=threshold for value,threshold in [(psi('memory','full'),5),(psi('io','full'),5),(psi('cpu','some'),50)]):
                    result['stop']='pressure or reserve'; break
                if not state(pm.fileno(),addr)&SWAPPED:
                    continue
                try:
                    if backend == "process-vm-readv":
                        read_remote(pid, addr)
                    elif len(os.pread(mem.fileno(),1,addr)) != 1:
                        raise OSError('short memory read')
                    result['read_pages']+=1
                    entry=state(pm.fileno(),addr)
                    if entry&PRESENT and not entry&SWAPPED:
                        result['present_after']+=1
                except OSError:
                    result['errors']+=1
                    result['stop']='read error'; break
                time.sleep(PAGE/(rate_mib*1024**2))
        finally:
            if mem: mem.close()
    verify(pid, expected)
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
