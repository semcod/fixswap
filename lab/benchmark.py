import json, time, os, sys
from pathlib import Path
from fixswap import policy

def simulate():
    # Synthetic availability trace, not a model of Linux reclaim.
    trace=[65,55,40,30,26,24,21,19,15,10,18,21,24,26,40,65]*10
    rows=[]
    for reserve in (10,20,30):
        for mode in ('fixed1','fixed60','adaptive'):
            current=60; changes=low=0
            for available in trace:
                target=policy(dict(total_kib=100,available_kib=available),reserve,current) if mode=='adaptive' else int(mode[5:])
                changes+=target!=current; low+=target==1; current=target
            rows.append(dict(mode=mode,reserve=reserve,samples=len(trace),changes=changes,low_preference_samples=low))
    return rows

def counters():
    p=Path('/sys/fs/cgroup')
    out={}
    for name in ('memory.current','memory.peak','memory.swap.current','memory.events','memory.pressure','memory.max','memory.swap.max'):
        try: out[name]=(p/name).read_text().strip()
        except OSError: out[name]=None
    return out

def pressure():
    before=counters(); blocks=[]; start=time.monotonic()
    for i in range(18):
        b=bytearray(8*1024*1024)
        for j in range(0,len(b),4096): b[j]=i+1
        blocks.append(b); time.sleep(.05)
    elapsed=time.monotonic()-start
    return dict(before=before,during=counters(),elapsed_seconds=elapsed,allocated_mib=144)

if __name__=='__main__':
    mode=sys.argv[1]; result=simulate() if mode=='simulate' else pressure()
    output=json.dumps(result,indent=2); print(output)
    if len(sys.argv)>2: Path(sys.argv[2]).write_text(output+'\n')
