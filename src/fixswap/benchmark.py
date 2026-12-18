"""Read-only ranking of observed windows; never changes kernel settings."""
import argparse, json, math, statistics
from collections import defaultdict
from .feedback import metrics, score

def rank(samples, reserve=20):
    if type(reserve) is not int or not 5<=reserve<=80: raise ValueError('invalid reserve')
    groups=defaultdict(list); rejected=0
    for a,b in zip(samples,samples[1:]):
        try:
            if a['current']!=b['current'] or not 0<b['t']-a['t']<=60: raise ValueError()
            m=metrics(a,b); cost=score(m,reserve)
            if not math.isfinite(cost): raise ValueError()
            groups[b['current']].append((cost,m['oom']))
        except (ValueError,KeyError,TypeError): rejected+=1
    rows=[dict(swappiness=k,windows=len(v),median_cost=statistics.median(x[0] for x in v),oom=sum(x[1] for x in v)) for k,v in groups.items()]
    rows.sort(key=lambda x:(x['oom']>0,x['median_cost']))
    return dict(schema='fixswap.benchmark/v1',observational_only=True,ranking=rows,rejected=rejected,recommendation=None,reason='Controlled workload required for causal comparison')

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('path'); p.add_argument('--reserve',type=int,default=20); a=p.parse_args(argv)
    from .bus import Session
    with open(a.path) as f:
        groups=defaultdict(list)
        for line in f:
            r=json.loads(line)
            if r.get('type')=='auto.decision': groups[r['correlation_id']].append(r['data']['sample'])
    with Session('.fixswap-uribus') as s:
        print(json.dumps({k:s.call('benchmark/rank',{'samples':v,'reserve':a.reserve})['result'] for k,v in groups.items()},indent=2))
