"""Conservative policy proposals from observational evidence; no kernel writes."""
import argparse,json,math,uuid
from pathlib import Path
from .setup import recommend,inventory
from .governance import event,append

def tune(hw, rankings=(), reserve=20, profile='ai'):
    base=recommend(hw,reserve,profile); policy=base['policy']; evidence=[]
    for row in rankings:
        v=row.get('swappiness'); n=row.get('windows'); cost=row.get('median_cost'); oom=row.get('oom')
        if type(v) is int and 0<=v<=200 and type(n) is int and n>=10 and type(cost) in (int,float) and math.isfinite(cost) and cost>=0 and oom==0:
            evidence.append(dict(swappiness=v,windows=n,median_cost=cost))
    evidence.sort(key=lambda r:r['median_cost'])
    candidates=[r for r in evidence if policy['low']<=r['swappiness']<=policy['high']]
    return dict(schema='fixswap.autotune/v1',policy=policy,hardware=base,observational_candidates=candidates,trial_candidate=candidates[0]['swappiness'] if candidates else None,apply=False,reason='Observational ranking cannot establish causality; baseline retained until controlled validation')

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('--profile',choices=['ai','desktop','server','embedded'],default='ai'); p.add_argument('--reserve',type=int,default=20); p.add_argument('--ranking'); p.add_argument('--policy-out'); p.add_argument('--event-log'); p.add_argument('--uri-state',default='.fixswap-uribus'); a=p.parse_args(argv)
    rows=[]
    if a.ranking:
        data=json.loads(Path(a.ranking).read_text()); rows=data.get('ranking',[]) if 'ranking' in data else [r for session in data.values() for r in session.get('ranking',[])]
    from .bus import Session
    with Session(a.uri_state) as s: result=s.call('policy/autotune',dict(rankings=rows,reserve=a.reserve,profile=a.profile))['result']
    if a.policy_out:
        with open(a.policy_out,'x') as f: json.dump(result['policy'],f,indent=2)
    if a.event_log:
        record=event('policy.autotune',result,str(uuid.uuid4())); record['process_uri']='proc://fixswap/policy/autotune'; append(a.event_log,record)
    print(json.dumps(result,indent=2))
