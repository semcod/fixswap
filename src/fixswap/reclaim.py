"""Bounded, opt-in remote memory prefetch. Never disables swap."""
import argparse
import ctypes as C
import json
import os
import time
from pathlib import Path
from . import memory
from .identity import verify, identity
from .sensitive_guard import require as require_safe

class IOVec(C.Structure):
    _fields_ = [('base', C.c_void_p), ('length', C.c_size_t)]

def psi():
    for line in Path('/proc/pressure/memory').read_text().splitlines():
        if line.startswith('full '):
            return float(line.split()[1].split('=')[1])
    raise RuntimeError('PSI unavailable')

def budget(m, reserve, batch, pressure):
    if pressure >= 5 or not m['swap_used_kib']:
        return 0
    return max(0, min(batch*1024, m['available_kib']-int(m['total_kib']*reserve/100), m['swap_used_kib']))*1024

def ranges(pid):
    # smaps reports swap per mapping, not individual swapped page locations.
    current = None
    for line in Path(f'/proc/{pid}/smaps').read_text().splitlines():
        fields = line.split()
        if len(fields)>=5 and '-' in fields[0] and len(fields[1])==4:
            lo,hi = (int(x,16) for x in fields[0].split('-'))
            current = (lo,hi) if fields[1]=='rw-p' else None
        elif line.startswith('Swap:') and current and int(fields[1])>0:
            yield current

def pidfd_open(pid):
    if hasattr(os, 'pidfd_open'):
        return os.pidfd_open(pid)
    import platform
    if platform.machine() not in ('x86_64', 'aarch64'):
        raise RuntimeError('pidfd fallback unsupported on this architecture')
    libc=C.CDLL(None,use_errno=True)
    libc.syscall.restype=C.c_long
    fd=libc.syscall(C.c_long(434),C.c_int(pid),C.c_uint(0))
    if fd<0:
        raise OSError(C.get_errno(),os.strerror(C.get_errno()))
    return fd


def run(pid, reserve=20, batch=16, limit=256, interval=1, apply=False, expected_identity=None):
    if pid<=1 or pid==os.getpid() or not 5<=reserve<=80 or not 1<=batch<=64 or not 1<=limit<=4096 or interval<1:
        raise ValueError('invalid parameters')
    initial=memory(); result={'pid':pid,'apply':apply,'before':initial,'advised_bytes':0,'batches':0}
    if initial['available_kib'] < initial['total_kib']*(reserve+5)/100:
        return dict(result,stop='start threshold')
    expected_identity = expected_identity if expected_identity is not None else identity(pid)
    verify(pid, expected_identity)
    if apply: require_safe(pid, expected_identity)
    fd=pidfd_open(pid)
    try:
        verify(pid, expected_identity)
        mappings=list(ranges(pid))
        verify(pid, expected_identity)
        if not apply:
            return dict(result, mappings=len(mappings), first_batch_bytes=budget(initial,reserve,batch,psi()),stop='dry-run')
        if os.geteuid()!=0: raise PermissionError('root required')
        libc=C.CDLL(None,use_errno=True)
        advise=libc.process_madvise
        advise.argtypes=[C.c_int,C.POINTER(IOVec),C.c_size_t,C.c_int,C.c_uint]; advise.restype=C.c_ssize_t
        page=os.sysconf('SC_PAGE_SIZE')
        for lo,hi in mappings:
            while lo<hi:
                verify(pid, expected_identity)
                from .auto import psi as system_psi
                if system_psi("io","full")>=5 or system_psi("cpu","some")>=50:
                    return dict(result,after=memory(),stop="io or cpu pressure")
                n=min(hi-lo, budget(memory(),reserve,batch,psi()),limit*1024**2-result['advised_bytes']); n=n//page*page
                if not n: return dict(result,after=memory(),stop='budget or pressure')
                require_safe(pid, expected_identity)
                vec=IOVec(lo,n); rc=advise(fd,C.byref(vec),1,3,0)
                if rc<=0:
                    if rc<0: raise OSError(C.get_errno(),os.strerror(C.get_errno()))
                    return dict(result,after=memory(),stop='no progress')
                result['advised_bytes']+=rc; result['batches']+=1; lo+=rc
                time.sleep(interval)
        return dict(result,after=memory(),stop='scan complete')
    finally: os.close(fd)

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('--pid',type=int,required=True); p.add_argument('--reserve',type=int,default=20); p.add_argument('--batch',type=int,default=16); p.add_argument('--limit',type=int,default=256); p.add_argument('--interval',type=int,default=1); p.add_argument('--apply',action='store_true'); a=p.parse_args(argv)
    try: print(json.dumps(run(**vars(a)),indent=2))
    except (OSError,ValueError,RuntimeError,AttributeError) as e: p.exit(1,f'reclaim stopped: {e}\n')
