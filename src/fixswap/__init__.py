import argparse
import json
import os
import time
from pathlib import Path

SWAPPINESS = Path('/proc/sys/vm/swappiness')

def memory():
    m = {k.rstrip(':'): int(v.split()[0]) for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
    return dict(total_kib=m['MemTotal'], available_kib=m['MemAvailable'], swap_used_kib=m['SwapTotal']-m['SwapFree'], swap_total_kib=m['SwapTotal'])

def policy(m, reserve=20, current=10):
    available = 100*m['available_kib']/m['total_kib']
    # Hysteresis: enable normal reclaim below reserve, return to low preference above reserve+5.
    return 60 if available < reserve else (1 if available >= reserve+5 else current)

def candidates():
    for p in Path('/proc').glob('[0-9]*/status'):
        try:
            d = dict(line.split(':',1) for line in p.read_text().splitlines() if ':' in line)
            n = int(d.get('VmSwap','0').split()[0])
            if n: yield {'pid':int(p.parent.name),'name':d['Name'].strip(),'swap_kib':n}
        except (OSError, ValueError, KeyError): continue

def main():
    import sys
    if len(sys.argv)>1 and sys.argv[1]=="recover":
        from .wizard import main as wizard_main
        return wizard_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="autonomous":
        from .autonomous import main as autonomous_main
        return autonomous_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="recover-multi":
        from .multi_recovery import main as multi_main
        return multi_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="recover-loop":
        from .continuous import main as loop_main
        return loop_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="tui":
        from .tui import main as tui_main
        return tui_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="pages":
        from .page_recovery import main as pages_main
        return pages_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="deploy":
        from .deployment import main as deploy_main
        return deploy_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="managed-service":
        from .managed_service import main as managed_main
        return managed_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="service":
        from .worker import main as worker_main
        return worker_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="autotune":
        from .autotune import main as autotune_main
        return autotune_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="probe":
        from .probe import main as probe_main
        return probe_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="benchmark":
        from .benchmark import main as benchmark_main
        return benchmark_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="telemetry":
        from .telemetry_service import main as telemetry_main
        return telemetry_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="serve":
        from .serve import main as serve_main
        return serve_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="setup":
        from .setup import main as setup_main
        return setup_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="uri":
        from .bus import main as bus_main
        return bus_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="feedback":
        from .feedback import main as feedback_main
        return feedback_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1]=="auto":
        from .auto import main as auto_main
        return auto_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1] in ("policy-check", "report"):
        from .governance import main as governance_main
        return governance_main(sys.argv[1:])
    if len(sys.argv)>1 and sys.argv[1]=="reclaim":
        from .reclaim import main as reclaim_main
        return reclaim_main(sys.argv[2:])
    if len(sys.argv)>1 and sys.argv[1] in ("nl", "dsl", "schema"):
        from .interface import main as interface_main
        return interface_main(sys.argv[1:])
    p=argparse.ArgumentParser(description='Adaptive Linux swap preference; dry run by default')
    p.add_argument('command', choices=['status','top','optimize','daemon','restore'])
    p.add_argument('--reserve',type=float,default=20)
    p.add_argument('--interval',type=float,default=5)
    p.add_argument('--apply',action='store_true')
    p.add_argument('--original',type=int,default=60,help='Explicit restore value')
    p.add_argument('--policy-file')
    p.add_argument('--event-log')
    a=p.parse_args()
    from .governance import load_policy, event, append
    import uuid
    correlation=str(uuid.uuid4())
    cfg=load_policy(a.policy_file) if a.policy_file else None
    if cfg: a.reserve=cfg['reserve']
    def emit(kind,data):
        if a.event_log: append(a.event_log,event(kind,data,correlation))
    if not 5<=a.reserve<=80 or a.interval<1 or not 0<=a.original<=200: p.error('invalid reserve, interval or original')
    if a.apply and os.geteuid()!=0: p.error('--apply requires root')
    if a.command=='top':
        print(json.dumps(sorted(candidates(),key=lambda x:x['swap_kib'],reverse=True)[:25],indent=2)); return
    original=int(SWAPPINESS.read_text())
    try:
        while True:
            m=memory(); current=int(SWAPPINESS.read_text()); target=a.original if a.command=='restore' else policy(m,a.reserve,current)
            print(json.dumps(dict(**m,available_percent=round(100*m['available_kib']/m['total_kib'],2),current=current,target=target,apply=a.apply)),flush=True)
            if cfg and a.command!='restore':
                pct=100*m['available_kib']/m['total_kib']; target=cfg['high'] if pct<a.reserve else cfg['low'] if pct>=a.reserve+cfg['hysteresis'] else current
            emit('policy.decision',dict(current=current,target=target,apply=a.apply,**m))
            if a.apply and a.command!='status' and target!=current:
                SWAPPINESS.write_text(str(target))
                emit('policy.applied',{'actual':int(SWAPPINESS.read_text()),'previous':current})
            if a.command!='daemon': break
            time.sleep(a.interval)
    except KeyboardInterrupt: pass
    finally:
        if a.command=='daemon' and a.apply: SWAPPINESS.write_text(str(original))
