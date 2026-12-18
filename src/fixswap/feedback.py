"""Read-only outcome evaluation; observational scores are not causal estimates."""
import argparse, json, os, math
from collections import defaultdict

def metrics(a,b):
    dt=b['t']-a['t']
    if dt<=0 or any(b[k]<a[k] for k in ('pin','pout','oom')): raise ValueError('invalid counter window')
    scale=os.sysconf('SC_PAGE_SIZE')/1048576/dt
    return {'ram':b['ram'],'mempsi':b['mempsi'],'iopsi':b['iopsi'],'swap_mib_s':((b['pin']-a['pin'])+(b['pout']-a['pout']))*scale,'oom':b['oom']-a['oom']}

def score(m,reserve=20):
    return 3*m['mempsi']+2*m['iopsi']+m['swap_mib_s']+2*max(0,reserve-m['ram'])+1000*m['oom']

def evaluate(a,b,c,reserve=20):
    before=metrics(a,b); after=metrics(b,c); delta=score(after,reserve)-score(before,reserve)
    return {'before':before,'after':after,'delta':delta,'outcome':'worse' if delta>5 else 'better' if delta< -5 else 'stable'}

def replay(rows,reserve=20):
    groups=defaultdict(list); outcomes=[]; scores=defaultdict(list)
    for r in rows:
        if r.get('type')=='auto.decision': groups[r['correlation_id']].append(r['data']['sample'])
    for samples in groups.values():
        for a,b,c in zip(samples,samples[1:],samples[2:]):
            try:
                m=metrics(b,c)
                if b['current']==c['current']: scores[b['current']].append(score(m,reserve))
                if a['current']==b['current']!=c['current']: outcomes.append({'from':b['current'],'to':c['current'],**evaluate(a,b,c,reserve)})
            except (ValueError,KeyError): continue
    ranking=sorted([{'swappiness':k,'windows':len(v),'mean_cost':sum(v)/len(v)} for k,v in scores.items()],key=lambda x:x['mean_cost'])
    return {'schema':'fixswap.feedback/v1','observational_only':True,'ranking':ranking,'transitions':outcomes}

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('path'); p.add_argument('--reserve',type=int,default=20); a=p.parse_args(argv)
    if not 5<=a.reserve<=80: p.error('invalid reserve')
    with open(a.path) as f: print(json.dumps(replay((json.loads(l) for l in f if l.strip()),a.reserve),indent=2))
