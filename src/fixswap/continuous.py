"""Bounded, explicitly authorized recovery campaign over URI Bus."""
import argparse
import json
import time
import math
from .identity import verify
from . import memory
from .terminal import Dashboard
from .profiler import Profile, detail
from .recovery_rate import next_rate, pressures


def campaign(call, *, pid, expected_identity, reserve=20, total_mib=256,
             batch_mib=16, rate_mib=4, backend='process-vm-readv',
             apply=False, progress=lambda x: None, adaptive_rate=False, max_rate_mib=16, auto_resume=False, max_wait_seconds=120, cancelled=lambda: False, carry_rate=False, cpu_policy="strict", cpu_baseline=None):
    if cpu_policy not in ("strict", "workstation", "differential"):
        raise ValueError("invalid CPU policy")
    if not all(type(v) is int for v in (pid,reserve,total_mib,batch_mib,rate_mib)) or not (pid>1 and 20<=reserve<=80 and 1<=total_mib<=32768 and 1<=batch_mib<=64 and 1<=rate_mib<=16):
        raise ValueError('invalid campaign parameters')
    if backend not in ('pread','process-vm-readv') or (apply and not expected_identity):
        raise ValueError('backend or explicit identity invalid')
    if type(max_rate_mib) is not int or not rate_mib <= max_rate_mib <= 16:
        raise ValueError('invalid rate ceiling')
    if type(max_wait_seconds) is not int or not 1 <= max_wait_seconds <= 3600:
        raise ValueError('invalid wait budget')
    if auto_resume and not adaptive_rate:
        raise ValueError('auto-resume requires adaptive-rate')
    waited=0.0; pauses=0; stop_detail=None
    def wait_safe():
        nonlocal waited, pauses
        pauses+=1; stable=0
        while waited < max_wait_seconds:
            if cancelled(): return False
            verify(pid,expected_identity)
            m=memory(); values=pressures()
            if len(values)!=3 or any(not math.isfinite(v) or v<0 for v in values):
                return False
            safe=(m['available_kib']>m['total_kib']*(reserve+7)/100 and values[0]<1 and values[1]<1 and values[2]<25)
            stable=stable+1 if safe else 0
            progress(dict(phase='WAIT',rounds=rounds,attempted_mib=attempted,observed_bytes=observed,rate_mib=0,waited_seconds=waited))
            if stable>=3: return True
            delay=min(2,max_wait_seconds-waited)
            start=time.monotonic(); time.sleep(delay); waited+=max(delay,time.monotonic()-start)
        return False
    current_rate=rate_mib
    attempted=observed=0; rounds=0; stop='budget reached'; started=time.monotonic()
    initial=memory(); last=initial; profile=Profile()
    while attempted<total_mib:
        if cancelled(): stop="cancelled"; break
        last=memory()
        if last['available_kib']<=last['total_kib']*(reserve+5)/100:
            if auto_resume and apply and wait_safe():
                current_rate=1; continue
            stop='reserve'; break
        if adaptive_rate and apply:
            values=pressures()
            valid=len(values)==3 and all(math.isfinite(v) and v>=0 for v in values)
            proposed=next_rate(current_rate,max_rate_mib,100*last['available_kib']/last['total_kib'],reserve,values,cpu_policy,cpu_baseline)
            if proposed == 0:
                if auto_resume and valid and wait_safe():
                    current_rate=1; continue
                stop_detail=dict(available_pct=100*last['available_kib']/last['total_kib'], pressures=list(values)); stop='adaptive pressure or unavailable PSI'; break
            current_rate=min(current_rate,proposed) if rounds == 0 and not carry_rate else proposed
        size=min(batch_mib,total_mib-attempted)
        args=dict(pid=pid,expected_identity=expected_identity,reserve=reserve,limit_mib=size,rate_mib=current_rate,backend=backend)
        if cpu_policy != 'strict': args['cpu_policy']=cpu_policy
        if cancelled(): stop='cancelled'; break
        response=call('pages/recover',args)
        if not isinstance(response,dict):
            raise RuntimeError('page recovery unavailable: invalid_response')
        if response.get('ok') is False:
            error=response.get('error')
            code=error.get('code') if isinstance(error,dict) else type(error).__name__ if error else 'recovery_error'
            raise RuntimeError(f'page recovery unavailable: {code}')
        r=response.get('result', response)
        if not isinstance(r,dict) or 'vm_swap_before_kib' not in r or 'vm_swap_after_kib' not in r:
            raise RuntimeError('page recovery unavailable: invalid_result')
        profile.add(r)
        rounds+=1; attempted+=size
        delta=r['vm_swap_before_kib']-r['vm_swap_after_kib']
        confirmed=min(max(0,delta)*1024,r['observed_present_bytes']) if apply else 0
        observed+=confirmed
        progress(dict(rounds=rounds,attempted_mib=attempted,observed_bytes=observed,rate_mib=current_rate,last=r,profile=profile.report()))
        if cancelled(): stop='cancelled'; break
        if not apply: stop='dry-run: one batch'; break
        if r['stop']=='pressure or reserve' and auto_resume and attempted<total_mib:
            if wait_safe():
                current_rate=1; continue
        if r['stop']!='scan complete': stop=r['stop']; stop_detail=r.get('stop_detail'); break
        if confirmed<=0: stop='no confirmed progress'; break
    return dict(stop_detail=stop_detail,profile=profile.report(),pid=pid,apply=apply,rounds=rounds,attempted_mib=attempted,observed_bytes=observed,stop=stop,final_rate_mib=current_rate,adaptive_rate=adaptive_rate,pauses=pauses,waited_seconds=waited,before=initial,after=memory(),elapsed_seconds=time.monotonic()-started)


def main(argv):
    from .bus import Session
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid',type=int,required=True)
    p.add_argument('--expected-identity',type=json.loads)
    for name,default in [('reserve',20),('total-mib',256),('batch-mib',16),('rate-mib',4)]: p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--backend',choices=['pread','process-vm-readv','auto'],default='process-vm-readv')
    p.add_argument('--adaptive-rate',action='store_true'); p.add_argument('--max-rate-mib',type=int,default=16)
    p.add_argument('--auto-resume',action='store_true'); p.add_argument('--max-wait-seconds',type=int,default=120)
    p.add_argument('--apply',action='store_true'); p.add_argument('--no-ui',action='store_true'); p.add_argument('--state',default='.fixswap-uribus')
    p.add_argument("--benchmark-report")
    a=vars(p.parse_args(argv)); path=a.pop('state'); ui=Dashboard(a['reserve'],enabled=not a.pop('no_ui'))
    try:
        from .backend_selection import resolve
        a["backend"] = resolve(a["backend"], a.pop("benchmark_report"))
        with Session(path,apply=a['apply']) as s:
            def progress(r):
                ui.draw(memory(),r.get('phase','BATCH COMPLETE'),f"Batches {r['rounds']} | observed {r['observed_bytes']/1048576:.2f} MiB | rate {r['rate_mib']} MiB/s | {detail(r.get('profile'))}")
            ui.draw(memory(),'START', 'Adaptive rate' if a['adaptive_rate'] else 'Fixed rate')
            result=campaign(s.call,**a,progress=progress)
            ui.finish(); print(json.dumps(result,indent=2))
    except KeyboardInterrupt: p.exit(130,'campaign interrupted; inspect audit log\n')
    except (OSError,ValueError,RuntimeError,ImportError,KeyError) as e: p.exit(1,f'campaign stopped: {e}\n')
