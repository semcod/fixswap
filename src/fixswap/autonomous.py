"""Bounded autonomous orchestration; dry-run unless explicitly enabled."""
import argparse
import json
import time
from importlib.metadata import version, PackageNotFoundError
from collections import Counter

def build_version():
    try: return version("fixswap")
    except PackageNotFoundError: return "unknown"
from .multi_recovery import multi
from .identity import verify, live_identities
from .bus_result import unwrap
from .oom_watch import OOMWatch, oom_events
from .adaptive_recovery import Feedback


def control(call, identities, *, cycles=10, total_mib=64, reserve=20, interval=5,
            apply=False, run=multi, identify=verify, sleep=time.sleep, emit=lambda row: None, events=oom_events, adaptive=False, budget=None, storage=False, hostguard_snapshot=None, recovery_window=False):
    if any(type(x) is not int for x in (cycles,total_mib,reserve,interval)) or not (1<=cycles<=10000 and 1<=total_mib<=32768 and 20<=reserve<=80 and 2<=interval<=300):
        raise ValueError('invalid controller bounds')
    if not isinstance(identities,list) or not 1<=len(identities)<=100:
        raise ValueError('explicit identities required')
    seen=set()
    for item in identities:
        if not isinstance(item,dict) or set(item)!={'pid','start_ticks','boot_id'} or type(item['pid']) is not int or item['pid']<=1 or item['pid'] in seen:
            raise ValueError('invalid identity')
        seen.add(item['pid'])
    feedback=Feedback()
    watch=OOMWatch()
    watch.update(events())
    attempted=observed=stable=0; stop='cycle limit'; completed=0
    modes=Counter(); started=time.monotonic(); cpu_started=time.process_time(); previous_skipped=set(); release=build_version()
    for i in range(cycles):
        if budget is not None and budget.remaining()==0:
            stop='persistent budget exhausted'; break
        active, skipped=live_identities(identities,identify)
        window=unwrap(call('policy/window',{'seconds':10})) if recovery_window else None
        plan=unwrap(call('policy/calibrate',dict(reserve=reserve,windows=3,interval=2)))
        if window is not None:
            plan=dict(plan,recovery_window=window)
            if plan.get('mode')=='recover' and window.get('ready') is not True:
                plan.update(mode='defer',reason='short IO window unavailable',rate_mib=0,batch_mib=0)
        mode=plan.get('mode'); completed=i+1
        if storage or hostguard_snapshot:
            from .hostguard_adapter import storage_report
            try: plan=dict(plan,storage=storage_report(call,hostguard_snapshot))
            except (OSError,ValueError,RuntimeError,KeyError) as exc: plan=dict(plan,storage={'error':type(exc).__name__,'advisory_only':True})
        oom=watch.update(events())
        if oom['state'] in ('increased','reset') or (apply and oom['state'] in ('unknown','baseline')):
            mode='protect'
            plan=dict(plan,reason='cross-cycle OOM '+oom['state'])
        row=dict(cycle=completed,mode=mode,reason=plan.get('reason'),apply=apply,oom=oom,active_identities=len(active),skipped_identities=skipped)
        keys={(x['pid'],x['reason']) for x in skipped}
        row.update(version=release, calibration=plan, newly_skipped=[x for x in skipped if (x['pid'],x['reason']) not in previous_skipped], remaining_mib=total_mib-attempted)
        previous_skipped=keys
        if mode not in ('observe','recover','defer','protect'):
            raise ValueError('invalid calibration mode')
        if not active and mode=='recover':
            mode='observe'; row.update(mode=mode,reason='no live authorized identities')
        modes[mode]+=1
        stable=stable+1 if mode=='recover' else 0
        if adaptive and mode!='recover': feedback.reset()
        if mode=='protect':
            emit(row); stop='protect'; break
        if stable>=2 and apply:
            rate=plan.get('rate_mib'); batch=plan.get('batch_mib')
            if type(rate) is not int or type(batch) is not int or rate not in (1,2,4) or batch!=rate*4:
                raise ValueError('invalid calibration recommendation')
            if adaptive: rate=feedback.select(rate); batch=rate*4
            size=min(batch,total_mib-attempted)
            if budget is not None:
                size=budget.reserve(size)
                if not size: stop='persistent budget exhausted'; break
                row['persistent_remaining_mib']=budget.remaining()
            recovery_start=time.monotonic()
            result=run(call,active,total_mib=size,reserve=reserve,batch_mib=size,rate_mib=rate,max_rate_mib=rate,apply=True,until_reserve=True,cpu_policy='workstation',kernel_aware=True,workload_score=True)
            used=result['attempted_mib']; gain=result['observed_bytes']
            if type(used) is not int or not 0<=used<=size or type(gain) is not int or gain<0: raise ValueError('invalid recovery accounting')
            if budget is not None: budget.record('recovery-result', {'reserved_mib':size,'attempted_mib':used,'observed_bytes':gain})
            attempted+=used; observed+=gain; row['recovery']=result; row['remaining_mib']=total_mib-attempted
            if adaptive and result['stop']=='budget reached' and gain and attempted<total_mib:
                recovery_elapsed=time.monotonic()-recovery_start
                after=unwrap(call('policy/calibrate',dict(reserve=reserve,windows=3,interval=2)))
                row['feedback']=feedback.update(used,gain,recovery_elapsed,plan.get('kernel',{}),dict(after.get('kernel',{}),mode=after.get('mode')),rate)
                row['post_calibration']=after
                if after.get('mode')!='recover': stable=0
                if after.get('mode')=='protect': stop='protect'
            if attempted>=total_mib: stop='budget reached'
            elif result['stop']!='budget reached' or not gain: stop='recovery stopped'
            emit(row)
            if stop!='cycle limit': break
        else:
            row['waiting_for_stability']=mode=='recover' and stable<2; emit(row)
        if completed<cycles: sleep(interval)
    return dict(schema='fixswap.autonomous/v1',apply=apply,cycles=completed,attempted_mib=attempted,observed_bytes=observed,stop=stop,version=release,mode_counts=dict(modes),elapsed_s=time.monotonic()-started,controller_cpu_s=time.process_time()-cpu_started)


def main(argv):
    from .bus import Session
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--identities-file',required=True)
    for key,default in [('cycles',10),('total-mib',64),('reserve',20),('interval',5)]: p.add_argument('--'+key,type=int,default=default)
    p.add_argument('--adaptive',action='store_true'); p.add_argument('--apply',action='store_true'); p.add_argument('--state',default='.fixswap-uribus')
    p.add_argument('--recovery-window',action='store_true'); p.add_argument('--hostguard-snapshot'); p.add_argument('--budget-db'); p.add_argument('--storage',action='store_true')
    a=vars(p.parse_args(argv)); path=a.pop('state'); filename=a.pop('identities_file')
    budget_path=a.pop('budget_db'); budget=None
    try:
        with open(filename) as f: identities=json.load(f)
        if budget_path:
            if not a['apply']: raise ValueError('budget database requires --apply')
            from .budget import Budget
            import hashlib
            key=hashlib.sha256(json.dumps(sorted(identities,key=lambda x:x['pid']),sort_keys=True).encode()).hexdigest()
            budget=Budget(budget_path,a['total_mib'],key)
            a['budget']=budget
        with Session(path,apply=a['apply']) as s:
            summary=control(s.call,identities,**a,emit=lambda row: print(json.dumps(row),flush=True))
            print(json.dumps(summary),flush=True)
    except KeyboardInterrupt: p.exit(130,'interrupted\n')
    except (OSError,ValueError,RuntimeError,ImportError,KeyError) as e: p.exit(1,f'stopped: {e}\n')

    finally:
        if budget is not None: budget.close()
