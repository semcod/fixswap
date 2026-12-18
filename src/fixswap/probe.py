"""Bounded, read-only CPU compression microbenchmark."""
import argparse, json, os, time, zlib, statistics
from pathlib import Path
from .setup import inventory
from .auto import psi
from .codecs import native_codecs

MIB=1024**2

def guard(reserve, size):
    hw=inventory()
    available=hw['available_bytes']; total=hw['ram_bytes']
    if hw['container'] or hw['cgroup_limited']:
        # Fail closed: host MemAvailable is not a container budget.
        rel=Path('/proc/self/cgroup').read_text().splitlines()
        entry=next((x[3:] for x in rel if x.startswith('0::')),None)
        if entry is None: raise ValueError('cgroup v2 required')
        root=Path('/sys/fs/cgroup'); leaf=root/entry.lstrip('/')
        for p in [leaf,*leaf.parents]:
            if p!=root and root not in p.parents: continue
            limit=(p/'memory.max').read_text().strip()
            if limit!='max':
                total=min(total,int(limit)); available=min(available,int(limit)-int((p/'memory.current').read_text()))
    if available-size*8 < total*reserve/100: raise ValueError('insufficient memory headroom')
    if psi('memory','full')>=5 or psi('io','full')>=5 or psi('cpu','some')>=50: raise ValueError('pressure too high')
    return hw

def probe(size_mib=2, repeats=3, reserve=20):
    if type(size_mib) is not int or not 1<=size_mib<=8 or type(repeats) is not int or not 1<=repeats<=5 or type(reserve) is not int or not 5<=reserve<=80: raise ValueError('invalid probe bounds')
    size=size_mib*MIB; hw=guard(reserve,size); rows=[]; native,missing=native_codecs()
    for name in ('pattern','random'):
        guard(reserve,size)
        data=(bytes(range(256))*(size//256)) if name=='pattern' else os.urandom(size)
        for codec,encode,decode in [('zlib-1',lambda x:zlib.compress(x,1),zlib.decompress),('zlib-6',lambda x:zlib.compress(x,6),zlib.decompress)]+[(n,e,lambda x,d=d:d(x,size)) for n,e,d in native]:
            enc=[]; dec=[]
            for _ in range(repeats):
                guard(reserve,size); t=time.perf_counter(); packed=encode(data); enc.append(size_mib/max(time.perf_counter()-t,1e-9))
                t=time.perf_counter(); restored=decode(packed); dec.append(size_mib/max(time.perf_counter()-t,1e-9))
                if restored!=data: raise ValueError('roundtrip failed')
            rows.append(dict(workload=name,codec=codec,ratio=len(packed)/size,encode_mib_s=statistics.median(enc),decode_mib_s=statistics.median(dec)))
    return dict(schema='fixswap.hardware-probe/v1',resources=hw,rows=rows,synthetic_workload=True,missing_codecs=missing,policy_recommendation=None,reason='Userspace codecs are not kernel zRAM/zswap benchmarks')

def main(argv):
    p=argparse.ArgumentParser(); p.add_argument('--size-mib',type=int,default=2); p.add_argument('--repeats',type=int,default=3); p.add_argument('--reserve',type=int,default=20); p.add_argument('--uri-state',default='.fixswap-uribus'); a=p.parse_args(argv)
    from .bus import Session
    with Session(a.uri_state) as s: print(json.dumps(s.call('benchmark/probe',dict(size_mib=a.size_mib,repeats=a.repeats,reserve=a.reserve))['result'],indent=2))
