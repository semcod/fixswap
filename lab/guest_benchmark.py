"""Run only inside a disposable Linux VM with configured swap, as root."""
import argparse, json, subprocess, time
from pathlib import Path
from fixswap import memory, policy
p=argparse.ArgumentParser(); p.add_argument('--confirm-disposable-vm',action='store_true',required=True); p.add_argument('--mode',choices=['fixed1','fixed10','fixed60','adaptive'],required=True); p.add_argument('--reserve',type=int,default=20); a=p.parse_args()
if not 5<=a.reserve<=80: p.error('invalid reserve')
if subprocess.run(['systemd-detect-virt','--vm'],capture_output=True).returncode: p.error('VM required')
if not any(x.split()[0]=='SwapTotal:' and int(x.split()[1])>0 for x in Path('/proc/meminfo').read_text().splitlines()): p.error('configure guest swap first')
s=Path('/proc/sys/vm/swappiness'); original=s.read_text().strip(); rows=[]
# A bounded anonymous-memory workload; guest only.
work=subprocess.Popen(['python3','-c','import time; b=bytearray(1400*1024*1024);\nfor r in range(12):\n for i in range(0,len(b),4096): b[i]=(b[i]+1)%256\n time.sleep(1)'])
try:
    while work.poll() is None:
        m=memory(); current=int(s.read_text()); target=policy(m,a.reserve,current) if a.mode=='adaptive' else int(a.mode[5:]); s.write_text(str(target))
        vm=dict(line.split() for line in Path('/proc/vmstat').read_text().splitlines()); rows.append(dict(time=time.monotonic(),**m,swappiness=target,pswpin=int(vm['pswpin']),pswpout=int(vm['pswpout']),psi=Path('/proc/pressure/memory').read_text())); time.sleep(1)
finally:
    if work.poll() is None: work.terminate(); work.wait()
    s.write_text(original)
print(json.dumps(dict(mode=a.mode,returncode=work.returncode,samples=rows),indent=2))
