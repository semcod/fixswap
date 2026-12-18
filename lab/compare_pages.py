"""Repeated guest-only comparison. Never activates a policy or changes swap."""
import argparse
import json
import math
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

BACKENDS = ('pread', 'process-vm-readv')


def summarize(rows):
    groups = {}
    for backend in BACKENDS:
        trials = [r for r in rows if r['backend'] == backend]
        good = [r for r in trials if r.get('confirmed')]
        groups[backend] = dict(trials=len(trials), confirmed=len(good),
            median_mib_s=statistics.median(r['net_mib_s'] for r in good) if good else None)
    eligible = [b for b,g in groups.items() if g['trials'] >= 3 and g['confirmed'] == g['trials']]
    return dict(groups=groups, recommendation=max(eligible,key=lambda b:groups[b]['median_mib_s']) if eligible else None, apply=False)


def psi_snapshot():
    out = {}
    for kind in ('memory','io','cpu'):
        try:
            for line in Path('/proc/pressure',kind).read_text().splitlines():
                fields=line.split(); out[kind+'.'+fields[0]]=int(next(x[6:] for x in fields[1:] if x.startswith('total=')))
        except (OSError,ValueError,StopIteration,IndexError):
            continue
    return out


def assess(backend, report, code, elapsed):
    r=report.get('result',{})
    before=r.get('vm_swap_before_kib'); after=r.get('vm_swap_after_kib')
    net=(before-after)/1024 if isinstance(before,int) and isinstance(after,int) else None
    confirmed=(code==0 and report.get('verdict')=='observed-recovery' and report.get('integrity') is True and net is not None and net>=1 and r.get('observed_present_bytes',0)>=1024**2 and r.get('errors')==0 and r.get('stop')=='scan complete')
    return dict(backend=backend, confirmed=confirmed, net_mib=net, net_mib_s=net/max(elapsed,1e-9) if net is not None else None, report=report, exit_code=code, elapsed_seconds=elapsed)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--confirm-disposable-vm',action='store_true',required=True)
    p.add_argument('--repeats',type=int,choices=range(3,6),default=3)
    a=p.parse_args()
    if subprocess.run(['systemd-detect-virt','--vm'],capture_output=True).returncode:
        p.error('VM required')
    rows=[]
    for i in range(a.repeats):
        for backend in (BACKENDS if i%2==0 else BACKENDS[::-1]):
            print(f'[{i+1}/{a.repeats}] {backend}',file=sys.stderr,flush=True)
            before=psi_snapshot(); cpu=resource.getrusage(resource.RUSAGE_CHILDREN); start=time.monotonic()
            proc=subprocess.run([sys.executable,str(Path(__file__).with_name('page_benchmark.py')),'--confirm-disposable-vm','--backend',backend],stdout=subprocess.PIPE,text=True)
            elapsed=time.monotonic()-start; end=resource.getrusage(resource.RUSAGE_CHILDREN); after=psi_snapshot()
            try: report=json.loads(proc.stdout)
            except ValueError: report={'verdict':'invalid-report'}
            row=assess(backend,report,proc.returncode,elapsed)
            row['child_cpu_seconds']=end.ru_utime+end.ru_stime-cpu.ru_utime-cpu.ru_stime
            row['psi_stall_us']={k:after[k]-v for k,v in before.items() if k in after and after[k]>=v}
            rows.append(row)
            time.sleep(2)
    result=summarize(rows); result['runs']=rows
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result['recommendation'] else 2

if __name__=='__main__':
    sys.exit(main())
