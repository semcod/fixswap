"""Rank explicitly authorized processes and recover within one shared budget."""
import argparse
import json
import time
import math
from .recovery_rate import pressures
from . import memory
from .identity import verify, live_identities
from .bus_result import unwrap
from .continuous import campaign
from .terminal import Dashboard
from .profiler import detail
from .activity import ActivityRanker
from .recovery_score import RecoveryRanker


def multi(call, identities, *, total_mib=256, reserve=20, batch_mib=16,
          rate_mib=4, max_rate_mib=16, backend='process-vm-readv',
          apply=False, progress=lambda x: None, identify=verify, run=campaign,
          until_reserve=False, observe=memory, cancelled=lambda: False, auto_resume=False, max_wait_seconds=120, cpu_policy="strict", kernel_aware=False, workload_score=False):
    if workload_score and not until_reserve: raise ValueError("workload-score requires until-reserve")
    if kernel_aware and not until_reserve: raise ValueError("kernel-aware requires until-reserve")
    if cpu_policy not in ("strict", "workstation", "differential") or (cpu_policy != "strict" and not until_reserve):
        raise ValueError("workstation policy requires until-reserve")
    if type(max_wait_seconds) is not int or not 1<=max_wait_seconds<=3600:
        raise ValueError("invalid wait budget")
    if auto_resume and not until_reserve:
        raise ValueError("auto-resume requires until-reserve")
    if type(total_mib) is not int or not 1<=total_mib<=32768:
        raise ValueError('invalid shared budget')
    if not all(type(v) is int for v in (reserve,batch_mib,rate_mib,max_rate_mib)) or not (20<=reserve<=80 and 1<=batch_mib<=64 and 1<=rate_mib<=max_rate_mib<=16):
        raise ValueError('invalid recovery settings')
    if not isinstance(identities,list) or not 1<=len(identities)<=100:
        raise ValueError('provide 1–100 explicit identities')
    allowed={}
    for item in identities:
        if not isinstance(item,dict) or set(item)!={'pid','start_ticks','boot_id'} or type(item['pid']) is not int or item['pid']<=1 or item['pid'] in allowed:
            raise ValueError('invalid or duplicate identity')
        allowed[item['pid']]=item
    active, skipped=live_identities(allowed.values(),identify)
    allowed={item['pid']:item for item in active}
    if not allowed: return dict(apply=apply,attempted_mib=0,observed_bytes=0,stop='candidates exhausted',results=[],eligible=0,skipped_identities=skipped)
    if until_reserve:
        return dynamic(call, allowed, total_mib=total_mib, reserve=reserve, batch_mib=batch_mib, rate_mib=rate_mib, max_rate_mib=max_rate_mib, backend=backend, apply=apply, progress=progress, identify=identify, run=run, observe=observe, cancelled=cancelled, auto_resume=auto_resume, max_wait_seconds=max_wait_seconds,cpu_policy=cpu_policy,kernel_aware=kernel_aware,workload_score=workload_score)
    rows=call('process/rank',dict(limit=100,min_swap_mib=1,pids=sorted(allowed)))
    rows=unwrap(rows)
    selected=sorted((r for r in rows if r['pid'] in allowed and r['identity']==allowed[r['pid']]),key=lambda r:(-r['swap_kib'],r['pid']))
    attempted=observed=0; results=[]; stop='candidates exhausted'
    for row in selected:
        if cancelled(): stop="cancelled"; break
        if attempted>=total_mib: stop='budget reached'; break
        pid=row['pid']
        if not live_identities([allowed[pid]],identify)[0]:
            continue
        size=min(total_mib-attempted,max(1,row['swap_kib']//1024))
        def report(r):
            progress(dict(r,pid=pid,session_attempted_mib=attempted+r['attempted_mib'],session_observed_bytes=observed+r['observed_bytes']))
        try:
            result=run(call,pid=pid,expected_identity=allowed[pid],total_mib=size,reserve=reserve,batch_mib=batch_mib,rate_mib=rate_mib,max_rate_mib=max_rate_mib,backend=backend,apply=apply,adaptive_rate=True,progress=report, **({"cancelled": cancelled} if run is campaign else {}))
        except (OSError,ValueError,RuntimeError,KeyError) as error:
            results.append(dict(pid=pid,attempted_mib=0,observed_bytes=0,stop='candidate error',error=type(error).__name__))
            continue
        results.append(result); attempted+=result['attempted_mib']; observed+=result['observed_bytes']
        if result['stop'] not in ('budget reached','no confirmed progress','dry-run: one batch'):
            stop=result['stop']; break
    if attempted>=total_mib and stop=='candidates exhausted': stop='budget reached'
    return dict(apply=apply,attempted_mib=attempted,observed_bytes=observed,stop=stop,results=results,eligible=len(selected))


def dynamic(call, allowed, *, total_mib, reserve, batch_mib, rate_mib,
            max_rate_mib, backend, apply, progress, identify, run, observe, cancelled=lambda: False, auto_resume=False, max_wait_seconds=120, cpu_policy="strict", kernel_aware=False, workload_score=False):
    """Refresh ranking between bounded batches; never expand authorization."""
    attempted=observed=0; results=[]; excluded=set(); eligible=set()
    stop='budget reached'; current=rate_mib; activity=RecoveryRanker() if workload_score else ActivityRanker()
    waited=0.0; pauses=0
    baseline = pressures()[2] if cpu_policy == "differential" else None
    if apply and cpu_policy == "differential" and (not math.isfinite(baseline) or not 0 <= baseline < 80):
        raise ValueError("differential requires valid initial CPU PSI below 80%")
    def wait_safe(pid):
        nonlocal waited, pauses
        pauses+=1; stable=0
        while waited<max_wait_seconds:
            if cancelled(): return False
            identify(pid,allowed[pid])
            m=observe(); v=pressures()
            if len(v)!=3 or any(not math.isfinite(x) or x<0 for x in v): return False
            if m['total_kib']<=0 or not 0<=m['available_kib']<=m['total_kib']: return False
            safe=m['available_kib']>m['total_kib']*(reserve+7)/100 and v[0]<1 and v[1]<1 and v[2]<(70 if cpu_policy != "strict" else 40)
            stable=stable+1 if safe else 0
            progress(dict(phase='WAIT',pid=pid,session_attempted_mib=attempted,session_observed_bytes=observed,waited_seconds=waited))
            if stable>=3: return True
            delay=min(2,max_wait_seconds-waited); start=time.monotonic(); time.sleep(delay); waited+=max(delay,time.monotonic()-start)
        return False
    kernel_report=None
    while attempted<total_mib:
        if cancelled(): stop="cancelled"; break
        m=observe(); total=m['total_kib']; available=m['available_kib']
        if total<=0 or not 0<=available<=total:
            stop='invalid memory metrics'; break
        headroom=int(available-total*(reserve+5)/100)//1024
        if headroom<1:
            stop='reserve'; break
        if kernel_aware:
            kernel_report=unwrap(call('kernel/assess',{}))
            if kernel_report['mode']!='recover':
                stop='kernel '+kernel_report['mode']; break
        rows=call('process/rank',dict(limit=100,min_swap_mib=1,pids=sorted(set(allowed)-excluded)))
        rows=unwrap(rows)
        rows=sorted((r for r in rows if r['pid'] in allowed and r['pid'] not in excluded and r['identity']==allowed[r['pid']] and r['swap_kib']>=1024),key=lambda r:(-r['swap_kib'],r['pid']))
        if not rows:
            stop='candidates exhausted'; break
        rows=activity.order(rows)
        if not rows:
            stop="no ranked candidates"; break
        eligible.update(r['pid'] for r in rows)
        row=rows[0]; pid=row['pid']
        if not live_identities([allowed[pid]],identify)[0]:
            excluded.add(pid); continue
        size=min(batch_mib,total_mib-attempted,headroom,row['swap_kib']//1024)
        def report(r):
            progress(dict(r,pid=pid,session_attempted_mib=attempted+r['attempted_mib'],session_observed_bytes=observed+r['observed_bytes']))
        cpu_started=time.process_time()
        try:
            r=run(call,pid=pid,expected_identity=allowed[pid],total_mib=size,reserve=reserve,batch_mib=size,rate_mib=current,max_rate_mib=max_rate_mib,backend=backend,apply=apply,adaptive_rate=True,progress=report, **({"cancelled": cancelled, "carry_rate": bool(results), "cpu_policy": cpu_policy, "cpu_baseline": baseline} if run is campaign else {}))
        except (OSError,ValueError,RuntimeError,KeyError) as error:
            results.append(dict(pid=pid,attempted_mib=0,observed_bytes=0,stop='candidate error',error=type(error).__name__))
            excluded.add(pid)
            continue
        used=r['attempted_mib']; gain=r['observed_bytes']
        if not 0<=used<=size or not 0<=gain<=used*1048576:
            raise RuntimeError('invalid batch accounting')
        attempted+=used; observed+=gain
        results.append(dict(pid=pid,attempted_mib=used,observed_bytes=gain,stop=r['stop'],profile=r.get('profile'),rate_mib=r.get('final_rate_mib',current),stop_detail=r.get('stop_detail'),controller_cpu_seconds=time.process_time()-cpu_started))
        if not apply: stop='dry-run: one batch'; break
        if r['stop'] not in ('budget reached','no confirmed progress'):
            if auto_resume and attempted<total_mib and r['stop'] in ('pressure or reserve','adaptive pressure or unavailable PSI'):
                if wait_safe(pid):
                    current=1; continue
                stop='cancelled' if cancelled() else 'resume unavailable or wait budget exhausted'; break
            stop=r['stop']; break
        if not used or not gain: excluded.add(pid)
        current=r.get('final_rate_mib',current)
    return dict(apply=apply,attempted_mib=attempted,observed_bytes=observed,stop=stop,results=results,eligible=len(eligible),until_reserve=True,waited_seconds=waited,pauses=pauses,cpu_baseline=baseline,kernel_report=kernel_report)


def select_identities(call, pids=None, discover=False):
    """Discovery is diagnostic only; explicit PIDs are resolved via URI Bus."""
    if discover:
        rows=call('process/rank',dict(limit=100,min_swap_mib=1))
        rows=unwrap(rows)
        return [r['identity'] for r in rows]
    if not pids or len(pids)>100 or len(set(pids))!=len(pids) or any(p<=1 for p in pids):
        raise ValueError('provide 1–100 distinct PIDs greater than 1')
    return [unwrap(call('process/identity',dict(pid=pid))) for pid in pids]


def main(argv):
    from .bus import Session
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group(required=True)
    group.add_argument('--identities',type=json.loads)
    group.add_argument('--identities-file')
    group.add_argument('--pid',type=int,action='append',dest='pids')
    group.add_argument('--discover',action='store_true',help='diagnostic only; never authorizes recovery')
    for name,default in [('total-mib',256),('reserve',20),('batch-mib',16),('rate-mib',4),('max-rate-mib',16)]: p.add_argument('--'+name,type=int,default=default)
    p.add_argument('--backend',choices=['pread','process-vm-readv','auto'],default='process-vm-readv')
    p.add_argument('--until-reserve',action='store_true'); p.add_argument('--apply',action='store_true'); p.add_argument('--no-ui',action='store_true'); p.add_argument('--state',default='.fixswap-uribus')
    p.add_argument("--benchmark-report")
    p.add_argument("--cpu-policy",choices=["strict","workstation","differential"],default="strict")
    p.add_argument("--kernel-aware",action="store_true")
    p.add_argument("--workload-score",action="store_true")
    p.add_argument("--auto-resume",action="store_true")
    p.add_argument("--max-wait-seconds",type=int,default=120)
    a=vars(p.parse_args(argv)); path=a.pop('state');
    discover=a.pop('discover'); pids=a.pop('pids'); filename=a.pop('identities_file')
    if discover and a['apply']: p.error('--discover cannot be combined with --apply; select explicit --pid values')
    if filename:
        try:
            with open(filename) as f: a['identities']=json.load(f)
        except (OSError,ValueError) as e: p.error(f'cannot read identities file: {e}')
    ui=Dashboard(a['reserve'],enabled=not a.pop('no_ui'))
    try:
        from .backend_selection import resolve
        a["backend"] = resolve(a["backend"], a.pop("benchmark_report"))
        with Session(path,apply=a['apply']) as s:
            if discover or pids:
                a['identities']=select_identities(s.call,pids,discover)
                if discover and not a['identities']:
                    print(json.dumps(dict(apply=False,stop='no candidates',results=[]))); return
            ui.draw(memory(),'START','Multi-process recovery')
            def progress(r):
                ui.draw(memory(),r.get('phase','RECOVERY'),f"PID {r['pid']} | observed {r['session_observed_bytes']/1048576:.2f} MiB | attempted {r['session_attempted_mib']} MiB | {detail(r.get('profile'))}")
            result=multi(s.call,**a,progress=progress)
            print(json.dumps(result,indent=2))
    except KeyboardInterrupt: p.exit(130,'interrupted\n')
    except (OSError,ValueError,RuntimeError,ImportError,KeyError) as e: p.exit(1,f'stopped: {e}\n')
    finally: ui.finish()
