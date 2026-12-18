"""Explicit, bounded guest-only benchmark; no host swap configuration changes."""
import argparse
import ctypes
import json
import mmap
import os
import subprocess
import sys
import time
from pathlib import Path

from fixswap import memory
from fixswap.identity import identity
from fixswap.page_recovery import recover, vm_swap, PAGE
from fixswap.terminal import Dashboard


def verdict(before, after, result):
    if before is None or after is None or before <= 0:
        return 'inconclusive'
    if result.get('present_after', 0) > 0 and before > after:
        return 'observed-recovery'
    return 'no-confirmed-recovery'


def target(size):
    if size not in (16*1024**2, 32*1024**2, 64*1024**2, 256*1024**2, 1024*1024**2, 4096*1024**2):
        raise ValueError("invalid target size")
    if size > 64*1024**2:
        if subprocess.run(["systemd-detect-virt", "--vm"], capture_output=True).returncode:
            raise RuntimeError("VM required")
        m = memory()
        if m["available_kib"] < m["total_kib"]*.30 + size/1024:
            raise RuntimeError("insufficient guest RAM")
    region = mmap.mmap(-1, size, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
    for i in range(0, size, PAGE):
        region[i] = 77
    # MADV_PAGEOUT, Linux >= 5.4. No artificial global memory pressure.
    libc = ctypes.CDLL(None, use_errno=True)
    address = ctypes.addressof(ctypes.c_char.from_buffer(region))
    libc.madvise.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    if libc.madvise(address, size, 21):
        raise OSError(ctypes.get_errno(), 'MADV_PAGEOUT failed')
    print('ready', flush=True)
    sys.stdin.readline()
    print(json.dumps({'integrity': all(region[i] == 77 for i in range(0, size, PAGE))}), flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--confirm-disposable-vm', action='store_true', required=True)
    p.add_argument('--backend', choices=['pread','process-vm-readv'], required=True)
    p.add_argument('--size-mib', type=int, default=32, choices=[16,32,64])
    a = p.parse_args()
    if subprocess.run(['systemd-detect-virt','--vm'], capture_output=True).returncode:
        p.error('VM required')
    m = memory()
    if m['swap_total_kib'] - m['swap_used_kib'] < a.size_mib*1024*2 or m['available_kib'] < m['total_kib']*.30 + a.size_mib*1024:
        p.error('insufficient guest RAM or free swap')
    child = subprocess.Popen([sys.executable, __file__, '_target', str(a.size_mib*1024**2)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        import select
        if not select.select([child.stdout], [], [], 30)[0] or child.stdout.readline().strip() != 'ready':
            raise RuntimeError('target not ready')
        deadline = time.monotonic()+10
        while time.monotonic()<deadline and (vm_swap(child.pid) or 0)<4096:
            time.sleep(.2)
        before = vm_swap(child.pid)
        if not before or before < 4096:
            print(json.dumps({'backend':a.backend,'verdict':'inconclusive','reason':'target has less than 4 MiB swapped'}))
            return 2
        ui = Dashboard(20)
        result = ui.watch(lambda: recover(child.pid, limit_mib=4, rate_mib=4, apply=True, expected_identity=identity(child.pid), backend=a.backend), True)
        after = vm_swap(child.pid)
        child.stdin.write('\n'); child.stdin.flush()
        integrity = json.loads(child.communicate(timeout=30)[0])['integrity']
        report = dict(backend=a.backend, verdict=verdict(before,after,result), integrity=integrity, result=result)
        print(json.dumps(report,indent=2))
        return 0 if integrity and report['verdict']=='observed-recovery' else 2
    finally:
        if child.poll() is None:
            child.kill(); child.wait()


if __name__ == '__main__':
    if len(sys.argv)==3 and sys.argv[1]=='_target':
        target(int(sys.argv[2]))
    else:
        sys.exit(main())
