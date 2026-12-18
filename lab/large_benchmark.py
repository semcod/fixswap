"""Disposable VM only: bounded recovery of a dedicated synthetic child."""
import argparse
import json
import resource
import select
import subprocess
import sys
import time
from pathlib import Path
from fixswap import memory
from fixswap.identity import identity
from fixswap.page_recovery import recover, vm_swap
from fixswap.profiler import Profile
from compare_pages import psi_snapshot
from page_benchmark import target

SIZES = (64, 256, 1024, 4096)


def sufficient(m, size):
    return (m['swap_total_kib']-m['swap_used_kib'] >= size*2048
            and m['available_kib'] >= m['total_kib']*.30+size*1024)


def run_batches(pid, expected, size, backend, rate, read=recover, observe=vm_swap):
    before = observe(pid)
    profile = Profile()
    attempted = observed = calls = 0
    stop = 'budget reached'
    start = time.monotonic()
    while attempted < size:
        batch = min(64, size-attempted)
        r = read(pid, reserve=20, limit_mib=batch, rate_mib=rate, apply=True,
                 expected_identity=expected, backend=backend)
        attempted += batch
        observed += r['observed_present_bytes']
        calls += r['read_calls']
        profile.add(r)
        if r['stop'] != 'scan complete' or r['errors']:
            stop = r['stop']; break
        if not r['observed_present_bytes']:
            stop = 'no progress'; break
    after = observe(pid)
    elapsed = max(time.monotonic()-start, 1e-9)
    net = (before-after)/1024 if before is not None and after is not None else None
    return dict(attempted_mib=attempted, observed_bytes=observed, net_mib=net,
                net_mib_s=net/elapsed if net is not None else None, elapsed_seconds=elapsed,
                read_calls=calls, stop=stop, profile=profile.report(), before_kib=before, after_kib=after)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--confirm-disposable-vm', action='store_true', required=True)
    p.add_argument('--size-mib', type=int, choices=SIZES, default=64)
    p.add_argument('--backend', choices=('pread','process-vm-readv'), required=True)
    p.add_argument('--rate-mib', type=int, choices=range(1,17), default=4)
    a = p.parse_args()
    if subprocess.run(['systemd-detect-virt','--vm'], capture_output=True).returncode:
        p.error('VM required')
    if not sufficient(memory(), a.size_mib):
        p.error('insufficient guest RAM or free swap')
    child = subprocess.Popen([sys.executable, __file__, '_target', str(a.size_mib*1024**2)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        if not select.select([child.stdout], [], [], 180)[0] or child.stdout.readline().strip() != 'ready':
            raise RuntimeError('target not ready')
        before = psi_snapshot(); cpu = resource.getrusage(resource.RUSAGE_SELF)
        if (vm_swap(child.pid) or 0) < a.size_mib*1024*.9:
            print(json.dumps(dict(verdict='inconclusive', reason='less than 90% target swapped'))); return 2
        result = run_batches(child.pid, identity(child.pid), a.size_mib, a.backend, a.rate_mib)
        end = resource.getrusage(resource.RUSAGE_SELF); after = psi_snapshot()
        child.stdin.write('\n'); child.stdin.flush()
        integrity = json.loads(child.communicate(timeout=180)[0])['integrity']
        confirmed = integrity and result['stop']=='budget reached' and (result['net_mib'] or 0)>=a.size_mib*.9
        print(json.dumps(dict(backend=a.backend, size_mib=a.size_mib, integrity=integrity,
            verdict='confirmed' if confirmed else 'inconclusive', result=result,
            controller_cpu_seconds=end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime,
            psi_stall_us={k:after[k]-v for k,v in before.items() if k in after and after[k]>=v}), indent=2))
        return 0 if confirmed else 2
    finally:
        if child.poll() is None:
            child.kill(); child.wait()

if __name__ == '__main__':
    if len(sys.argv)==3 and sys.argv[1]=='_target':
        target(int(sys.argv[2]))
    else:
        sys.exit(main())
