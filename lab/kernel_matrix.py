"""Read-only benchmark of preconfigured disposable QEMU guests."""
import argparse, json, os, subprocess, sys, time, statistics
from pathlib import Path

def snapshot():
    vm = dict(x.split() for x in Path('/proc/vmstat').read_text().splitlines())
    psi = {x.split()[0]: int(dict(y.split('=') for y in x.split()[1:])['total']) for x in Path('/proc/pressure/memory').read_text().splitlines()}
    return {'in':int(vm['pswpin']), 'out':int(vm['pswpout']), 'oom':int(vm['oom_kill']), 'stall':psi['full']}

def delta(a,b):
    if any(b[k]<a[k] for k in a): raise ValueError('counter reset')
    return {k:b[k]-a[k] for k in a}

def inventory():
    swaps=Path('/proc/swaps').read_text(); z=Path('/sys/module/zswap/parameters/enabled')
    devices=[]
    for p in Path('/sys/block').glob('zram*'):
        devices.append({'name':p.name,'algorithm':(p/'comp_algorithm').read_text().strip(),'stats':(p/'mm_stat').read_text().strip()})
    return {'swaps':swaps,'zswap':z.read_text().strip() if z.exists() else 'unknown','zram':devices,'swappiness':int(Path('/proc/sys/vm/swappiness').read_text()),'kernel':os.uname().release}

def validate(mode, inv):
    active=[x.split()[0] for x in inv['swaps'].splitlines()[1:] if x.strip()]
    if not active: raise ValueError('no active swap')
    z=[x for x in active if Path(x).name.startswith('zram')]
    if mode.startswith('zram-'):
        if len(z)!=len(active) or inv['zswap']!='N' or not all(any(d['name']==Path(x).name and '['+mode[5:]+']' in d['algorithm'] for d in inv['zram']) for x in z): raise ValueError('unexpected zram configuration')
    elif z or inv['zswap']!=('Y' if mode=='zswap' else 'N'): raise ValueError('unexpected disk swap configuration')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['disk','zram-lz4','zram-zstd','zswap'],required=True); p.add_argument('--confirm-disposable-vm',action='store_true',required=True); p.add_argument('--mib',type=int,default=1400); a=p.parse_args()
    if not 64<=a.mib<=1600: p.error('invalid workload size')
    if subprocess.run(['systemd-detect-virt','--vm'],capture_output=True,text=True).stdout.strip() not in ('qemu','kvm') or subprocess.run(['systemd-detect-virt','--container'],capture_output=True).returncode==0: p.error('isolated QEMU guest required')
    inv=inventory(); validate(a.mode,inv); before=snapshot(); start=time.monotonic(); lat=[]
    code='import sys,time; b=bytearray(int(sys.argv[1])*1048576);\nfor r in range(8):\n for i in range(0,len(b),4096): b[i]=(b[i]+1)%256\n time.sleep(.5)'
    with subprocess.Popen([sys.executable,'-c',code,str(a.mib)]) as work:
        try:
            while work.poll() is None:
                t=time.monotonic(); time.sleep(.05); lat.append(max(0,time.monotonic()-t-.05)*1000)
                if time.monotonic()-start>120: raise TimeoutError('workload timeout')
        finally:
            if work.poll() is None: work.kill()
    d=delta(before,snapshot()); print(json.dumps({'mode':a.mode,'inventory':inv,'after':inventory(),'elapsed_s':time.monotonic()-start,'workload_exit':work.returncode,'scheduler_delay_p95_ms':sorted(lat)[min(len(lat)-1,int(len(lat)*.95))] if lat else None,'delta':d,'status':'FAIL' if work.returncode or d['oom'] else 'NO_SWAP_ACTIVITY' if not(d['in'] or d['out']) else 'MEASURED'},indent=2))
if __name__=='__main__': main()
