"""Bounded autonomous orchestration; dry-run unless explicitly enabled."""
import argparse
import json
import time
from .multi_recovery import multi
from .identity import verify, live_identities
from .bus_result import unwrap
from .oom_watch import OOMWatch, oom_events


def control(call, identities, *, cycles=10, total_mib=64, reserve=20, interval=5,
            apply=False, run=multi, identify=verify, sleep=time.sleep, emit=lambda row: None, events=oom_events):
    if any(type(x) is not int for x in (cycles,total_mib,reserve,interval)) or not (1<=cycles<=10000 and 1<=total_mib<=32768 and 20<=reserve<=80 and 2<=interval<=300):
        raise ValueError('invalid controller bounds')
    if not isinstance(identities,list) or not 1<=len(identities)<=100:
        raise ValueError('explicit identities required')
    seen=set()
    for item in identities:
        if not isinstance(item,dict) or set(item)!={'pid','start_ticks','boot_id'} or type(item['pid']) is not int or item['pid']<=1 or item['pid'] in seen:
            raise ValueError('invalid identity')
        seen.add(item['pid'])
    watch=OOMWatch()
    watch.update(events())
    attempted=observed=stable=0; stop='cycle limit'; completed=0
    for i in range(cycles):
        active, skipped=live_identities(identities,identify)
        plan=unwrap(call('policy/calibrate',dict(reserve=reserve,windows=3,interval=2)))
        mode=plan.get('mode'); completed=i+1
        oom=watch.update(events())
        if oom['state'] in ('increased','reset') or (apply and oom['state'] in ('unknown','baseline')):
            mode='protect'
            plan=dict(plan,reason='cross-cycle OOM '+oom['state'])
        row=dict(cycle=completed,mode=mode,reason=plan.get('reason'),apply=apply,oom=oom,active_identities=len(active),skipped_identities=skipped)
        if mode not in ('observe','recover','defer','protect'):
            raise ValueError('invalid calibration mode')
        if not active and mode=='recover':
            mode='observe'; row.update(mode=mode,reason='no live authorized identities')
        stable=stable+1 if mode=='recover' else 0
        if mode=='protect':
            emit(row); stop='protect'; break
        if stable>=2 and apply:
            rate=plan.get('rate_mib'); batch=plan.get('batch_mib')
            if type(rate) is not int or type(batch) is not int or rate not in (1,2,4) or batch!=rate*4:
                raise ValueError('invalid calibration recommendation')
            size=min(batch,total_mib-attempted)
            result=run(call,active,total_mib=size,reserve=reserve,batch_mib=size,rate_mib=rate,max_rate_mib=rate,apply=True,until_reserve=True,cpu_policy='workstation',kernel_aware=True,workload_score=True)
            used=result['attempted_mib']; gain=result['observed_bytes']
            if type(used) is not int or not 0<=used<=size or type(gain) is not int or gain<0: raise ValueError('invalid recovery accounting')
            attempted+=used; observed+=gain; row['recovery']=result
            if attempted>=total_mib: stop='budget reached'
            elif result['stop']!='budget reached' or not gain: stop='recovery stopped'
            emit(row)
            if stop!='cycle limit': break
        else:
            row['waiting_for_stability']=mode=='recover' and stable<2; emit(row)
        if completed<cycles: sleep(interval)
    return dict(schema='fixswap.autonomous/v1',apply=apply,cycles=completed,attempted_mib=attempted,observed_bytes=observed,stop=stop)


def main(argv):
    from .bus import Session
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--identities-file',required=True)
    for key,default in [('cycles',10),('total-mib',64),('reserve',20),('interval',5)]: p.add_argument('--'+key,type=int,default=default)
    p.add_argument('--apply',action='store_true'); p.add_argument('--state',default='.fixswap-uribus')
    a=vars(p.parse_args(argv)); path=a.pop('state'); filename=a.pop('identities_file')
    try:
        with open(filename) as f: identities=json.load(f)
        with Session(path,apply=a['apply']) as s:
            print(json.dumps(control(s.call,identities,**a,emit=lambda row: print(json.dumps(row),flush=True)),flush=True))
    except KeyboardInterrupt: p.exit(130,'interrupted\n')
    except (OSError,ValueError,RuntimeError,ImportError,KeyError) as e: p.exit(1,f'stopped: {e}\n')
