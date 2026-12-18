"""Local contracts; not a claim of upstream conformance."""
import json, os, uuid, datetime, argparse
from pathlib import Path

def load_policy(path):
    d=json.loads(Path(path).read_text())
    bounds={'reserve':(5,80),'hysteresis':(1,10),'low':(0,200),'high':(0,200),'psi_full_max':(1,100),'batch_max_mib':(1,64)}
    if set(d)!=set(bounds)|{'schema','allow_swapoff','allow_kill'} or d['schema']!='fixswap.policy/v1': raise ValueError('invalid policy schema')
    for k,(lo,hi) in bounds.items():
        if type(d[k]) is not int or not lo<=d[k]<=hi: raise ValueError(k)
    if d['allow_swapoff'] is not False or d['allow_kill'] is not False or d['low']>d['high']: raise ValueError('unsafe policy')
    return d

def event(kind, payload, correlation):
    return {'schema':'fixswap.event/v1','id':str(uuid.uuid4()),'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat(),'type':kind,'process_uri':'fixswap://memory/optimize','resource_urn':'urn:fixswap:memory:local','correlation_id':correlation,'data':payload}

def append(path, record):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
    try:
        data=(json.dumps(record,separators=(',',':'))+'\n').encode(); n=os.write(fd,data)
        if n!=len(data): raise OSError('partial event write')
    finally: os.close(fd)

def report(path):
    rows=[json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    counts={}
    for row in rows:
        if row['schema']!='fixswap.event/v1': raise ValueError('unknown event')
        k=row['type']; counts[k]=counts.get(k,0)+1
    return {'schema':'fixswap.report/v1','events':len(rows),'counts':counts,'mode':'read-only projection'}

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['policy-check','report']);p.add_argument('path');a=p.parse_args(argv)
    print(json.dumps(load_policy(a.path) if a.command=='policy-check' else report(a.path),indent=2))
