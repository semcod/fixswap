"""Bounded, explicitly authorized recovery campaign over URI Bus."""
import argparse
import json
import time
from . import memory
from .terminal import Dashboard


def campaign(call, *, pid, expected_identity, reserve=20, total_mib=256,
             batch_mib=16, rate_mib=4, backend='process-vm-readv',
             apply=False, progress=lambda x: None):
    if not all(type(v) is int for v in (pid,reserve,total_mib,batch_mib,rate_mib)) or not (pid>1 and 20<=reserve<=80 and 1<=total_mib<=32768 and 1<=batch_mib<=64 and 1<=rate_mib<=16):
        raise ValueError('invalid campaign parameters')
    if backend not in ('pread','process-vm-readv') or (apply and not expected_identity):
        raise ValueError('backend or explicit identity invalid')
    attempted=observed=0; rounds=0; stop='budget reached'; started=time.monotonic()
    initial=memory(); last=initial
    while attempted<total_mib:
        last=memory()
        if last['available_kib']<=last['total_kib']*(reserve+5)/100:
            stop='reserve'; break
        size=min(batch_mib,total_mib-attempted)
        args=dict(pid=pid,expected_identity=expected_identity,reserve=reserve,limit_mib=size,rate_mib=rate_mib,backend=backend)
        response=call('pages/recover',args)
        r=response.get('result',response)
        rounds+=1; attempted+=size
        delta=r['vm_swap_before_kib']-r['vm_swap_after_kib']
        confirmed=min(max(0,delta)*1024,r['observed_present_bytes']) if apply else 0
        observed+=confirmed
        progress(dict(rounds=rounds,attempted_mib=attempted,observed_bytes=observed,last=r))
        if not apply: stop='dry-run: one batch'; break
        if r['stop']!='scan complete': stop=r['stop']; break
        if confirmed<=0: stop='no confirmed progress'; break
    return dict(pid=pid,apply=apply,rounds=rounds,attempted_mib=attempted,observed_bytes=observed,stop=stop,before=initial,after=memory(),elapsed_seconds=time.monotonic()-started)


def main(argv):
    from .bus import Session
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True)
    p.add_argument('--expected-identity',type=json.loads)
    for name,default in [('reserve',20),('total-mib',256),('batch-mib',16),('rate-mib',4)]: p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--backend',choices=['pread','process-vm-readv'],default='process-vm-readv')
    p.add_argument('--apply',action='store_true'); p.add_argument('--no-ui',action='store_true'); p.add_argument('--state',default='.fixswap-uribus')
    a=vars(p.parse_args(argv)); path=a.pop('state'); ui=Dashboard(a['reserve'],enabled=not a.pop('no_ui'))
    try:
        with Session(path,apply=a['apply']) as s:
            def progress(r):
                ui.draw(memory(),'BATCH COMPLETE',f"Batches {r['rounds']} | observed {r['observed_bytes']/1048576:.2f} MiB")
            result=campaign(s.call,**a,progress=progress)
            ui.finish(); print(json.dumps(result,indent=2))
    except KeyboardInterrupt: p.exit(130,'campaign interrupted; inspect audit log\n')
    except (OSError,ValueError,RuntimeError,ImportError,KeyError) as e: p.exit(1,f'campaign stopped: {e}\n')
